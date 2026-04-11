from openai import OpenAI
import requests
import json
from datetime import datetime
import rospy
from std_msgs.msg import Empty
import os
from pathlib import Path

BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-chat"
API_KEY = "sk-a065e6274a2c4fdd849bbe5a8dfca5e0"


class TaskGenClient:
    def __init__(self, log_dir: str = "logs/"):
        self.client = OpenAI(
            api_key=API_KEY,
            base_url=BASE_URL,
        )
        # 获取当前脚本目录
        base_dir = Path(__file__).resolve().parent

        if log_dir is None:
            self.log_dir = base_dir.parent / "logs"
        else:
            log_path = Path(log_dir)
            self.log_dir = (
                log_path if log_path.is_absolute() else base_dir.parent / log_path
            )

        # 统一成绝对路径
        self.log_dir = self.log_dir.resolve()

        # 创建目录
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.llm_continue = False

    def call_llm(self, prompt: str) -> str:
        print("\033[94m[INFO]: Calling LLM ...\033[0m")
        response = self.client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            stream=False,
            response_format={"type": "json_object"},
        )
        print("\033[94m[INFO]: LLM Response Received\033[0m")
        result = response.choices[0].message.content or "{}"

        # Get the usage of the chat
        # hit_usage = response.usage.prompt_cache_hit_tokens
        # miss_usage = response.usage.prompt_cache_miss_tokens
        # print(f"Hit Usage: {hit_usage}, Miss Usage: {miss_usage}")

        # Log the input and output
        prompt = json.loads(prompt)
        result = json.loads(result)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_file_path = self.log_dir / f"{timestamp}_call_llm_log.json"
        with open(log_file_path, "w") as log_file:
            json.dump({"prompt": prompt, "result": result}, log_file, indent=4)

        return json.dumps(result)

    def call_llm_manual(self, prompt: str) -> str:
        if not hasattr(self, "trigger_sub") or not self.trigger_sub:
            #创建一个订阅器：
            # 监听 topic: /llm_continue
            # 消息类型: Empty 没有数据  只表示触发一下
            # 回调函数: _llm_continue_cb
            self.trigger_sub = rospy.Subscriber(
                "/llm_continue", Empty, self._llm_continue_cb
            )

        prompt_file_dir = self.log_dir / "llm_manual_prompt.json"
        result_file_dir = self.log_dir / "llm_manual_result.json"
        with open(prompt_file_dir, "w") as prompt_file:
            json.dump(json.loads(prompt), prompt_file, indent=4)
        with open(result_file_dir, "w") as result_file:
            result_file.write("")

        # 阻塞等待
        while not self.llm_continue:
            rospy.sleep(1)
        self.llm_continue = False

        with open(result_file_dir, "r") as result_file:
            result = result_file.read()

        os.remove(prompt_file_dir)
        os.remove(result_file_dir)

        # Log the input and output
        prompt = json.loads(prompt)
        result = json.loads(result)
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_file_path = self.log_dir / f"llm_{timestamp}_log.json"
        with open(log_file_path, "w") as log_file:
            json.dump({"prompt": prompt, "result": result}, log_file, indent=4)

        return json.dumps(result)

    def _llm_continue_cb(self, msg: Empty):
        self.llm_continue = True

    def get_balance(self):
        url = f"{BASE_URL}/user/balance"
        payload = {}
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        }
        response = requests.request("GET", url, headers=headers, data=payload)
        return json.loads(response.text)["balance_infos"][0]["total_balance"]


if __name__ == "__main__":
    client = TaskGenClient()
    print(
        client.call_llm(
            json.dumps({"question": "What is the capital of France?", "format": "json"})
        )
    )
    print(client.get_balance())
