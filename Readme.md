A Selenium-based automation tool for automatically playing recorded lectures on Ewha Womans University Cyber Campus (Panopto).  
This tool detects each lecture page, clicks the "Watch VOD" button, and waits until the lecture is fully completed.

### Features

- Automated login session persistence (via Chrome user-data profile)
- Sequential playback of lecture video pages
- Human-like interaction for autoplay bypass (Panopto)
- Auto wait until completion (or fallback timer)
- Supports multiple lecture pages list

> ⚠️ Disclaimer  
> This project is for personal learning and automation study purposes only.  
> Please follow your university’s academic policy when using this tool.

⸻

📌 Usage (사용 방법)

## 🚀 Usage

1️⃣ Clone this repository

```bash
git clone https://github.com/<your-id>/ewha-videoplayer.git
cd ewha-videoplayer

2️⃣ Install required packages

pip install -r requirements.txt

(또는 pip install selenium webdriver-manager)

3️⃣ Set your Chrome profile path

autolec.py 상단에 다음 경로가 정확한지 확인

CHROME_USER_DATA_DIR = "/Users/<yourname>/soyun/ewha-videoplayer/selenium_profile"
CHROME_PROFILE_NAME = "Default"

4️⃣ First-time login required

python autolec.py

▶ 자동으로 Chrome이 실행됩니다.
▶ 이화여대 사이버캠퍼스 페이지에서 직접 로그인하세요.
▶ 로그인 완료 후 터미널에서 Enter 키를 누르세요.

5️⃣ Automatic playback
	•	스크립트가 강의 페이지 목록을 순서대로 열고
	•	“동영상 보기 / Watch VOD” 클릭
	•	자동으로 재생 + 완료까지 대기
	•	다음 강의로 이동합니다 🎬

⸻

🔁 다음 실행부터는?

이제 로그인한 상태가 저장되었기 때문에,
그냥 다음 명령만 실행하면 됩니다:

python autolec.py
```
