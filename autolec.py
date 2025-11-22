import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager


# ============================================================
# 1) 이화 사이버캠퍼스 "강의 상세 페이지" URL들
#    → 네 강의들 URL로 교체해서 사용
# ============================================================

LECTURE_PAGES = [
    # "https://cyber.ewha.ac.kr/mod/panopto/view.php?id=2617338",
    "https://cyber.ewha.ac.kr/mod/panopto/view.php?id=2643262",
    "https://cyber.ewha.ac.kr/mod/panopto/view.php?id=2643275",
    "https://cyber.ewha.ac.kr/mod/panopto/view.php?id=2644457",
]

# Panopto 영상 길이를 정확히 못 읽는 경우를 대비한
# “최소 시청 시간(초)” – 필요하면 수정 (지금은 20분)
FALLBACK_WATCH_SECONDS = 20 * 60


# ============================================================
# 2) 크롬 프로필 경로 (로그인 유지용)
# ============================================================

CHROME_USER_DATA_DIR = "/Users/jemdori/soyun/ewha-videoplayer/selenium_profile"
CHROME_PROFILE_NAME = "Default"


def create_driver():
    """Selenium용 크롬 드라이버 생성"""
    options = Options()

    # 우리가 만든 전용 프로필 사용 (여기에 로그인 쿠키 저장됨)
    options.add_argument(f"--user-data-dir={CHROME_USER_DATA_DIR}")
    options.add_argument(f"--profile-directory={CHROME_PROFILE_NAME}")

    # Mac + Selenium에서 자주 나는 DevToolsActivePort 문제 회피용 옵션
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--remote-debugging-port=9222")
    options.add_argument("--disable-software-rasterizer")
    options.add_argument("--disable-features=IsolateOrigins,site-per-process")

    # 필요하면 헤드리스 실행
    # options.add_argument("--headless=new")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.maximize_window()
    return driver


# ============================================================
# 3) 로그인 여부 확인 + 필요 시 한 번만 수동 로그인
# ============================================================

def ensure_logged_in(driver):
    """
    1) https://cyber.ewha.ac.kr/ 접속
    2) SSO 로그인 페이지 또는 로그인 폼이 보이면
       → 사용자에게 '로그인하고 엔터 치세요' 라고 안내
    3) 이미 로그인된 상태면 그냥 통과
    """
    print("🔐 로그인 상태 확인 중...")

    driver.get("https://cyber.ewha.ac.kr/")
    time.sleep(3)

    current_url = driver.current_url
    print(f"   현재 URL: {current_url}")

    # SSO 도메인으로 리다이렉트 되었는지 체크
    if "sso.ewha.ac.kr" in current_url.lower():
        print("➡ SSO 로그인 페이지로 리다이렉트됨. 브라우저에서 직접 로그인해줘.")
        input("   로그인 다 끝나고 사이버캠퍼스 메인/강의 목록까지 들어간 뒤, 여기서 엔터 눌러줘 : ")
        return

    # URL에는 sso가 없지만, 로그인 폼일 수도 있으니 대충 폼 요소로 체크
    page_source_lower = driver.page_source.lower()
    login_keywords = ["로그인", "아이디", "비밀번호", "password", "login"]

    if any(kw in page_source_lower for kw in login_keywords):
        print("⚠ 로그인 화면이 감지된 것 같아요.")
        print("   브라우저에서 직접 로그인한 뒤, 이 창으로 돌아와서 엔터를 눌러줘.")
        input("   >>> 로그인 완료 후 엔터 : ")
    else:
        print("✅ 이미 로그인된 상태로 보입니다.")


# ============================================================
# 4) Panopto 쪽에서 “사람이 누른 것 같은” 중앙 클릭
# ============================================================

def click_center_like_human(driver):
    """
    현재 탭에서 화면 중앙을 실제 사람이 클릭한 것처럼 이벤트 전송.
    Panopto의 재생 버튼 오버레이가 중앙 근처에 있기 때문에,
    이걸 여러 번 호출해서 자동재생을 유도한다.
    """
    try:
        clicked = driver.execute_script("""
            var x = window.innerWidth / 2;
            var y = window.innerHeight / 2;
            var el = document.elementFromPoint(x, y);
            if (!el) {
                return false;
            }
            ['mousemove','mousedown','mouseup','click'].forEach(function(type){
                var e = new MouseEvent(type, {
                    view: window,
                    bubbles: true,
                    cancelable: true
                });
                el.dispatchEvent(e);
            });
            return true;
        """)
        return bool(clicked)
    except Exception as e:
        print(f"   ⚠ 중앙 클릭 중 오류: {e}")
        return False


def get_video_state(driver):
    """
    Panopto 페이지의 최상단 문서에서 <video>를 찾아 상태를 읽는다.
    Panopto가 shadow DOM / 커스텀 엘리먼트를 쓰면 못 찾을 수 있음 → 그땐 has:False.
    """
    try:
        state = driver.execute_script("""
            var v = document.querySelector('video');
            if (!v) return {has:false};

            return {
                has: true,
                current: v.currentTime || 0,
                total: v.duration || 0,
                ended: v.ended || false,
                paused: v.paused || false
            };
        """)
        return state or {"has": False}
    except Exception as e:
        print(f"   ⚠ video 상태 읽기 오류: {e}")
        return {"has": False}


# ============================================================
# 5) 한 개 동영상이 끝날 때까지 기다리는 함수
# ============================================================

def wait_for_video_end(driver, min_ratio=0.95, timeout_sec=3 * 60 * 60):
    """
    Panopto 영상이 끝날 때(ended) 또는 min_ratio(기본 95%) 이상 볼 때까지 대기.
    - 먼저 여러 번 중앙 클릭해서 재생 시도
    - <video> DOM에 접근 가능하면 currentTime/duration으로 진행률 체크
    - DOM 접근이 끝까지 안 되면 FALLBACK_WATCH_SECONDS 만큼 그냥 기다림
    """
    print("   🎬 영상 자동 재생 + 진행 상황 감시 시작...")
    time.sleep(5)  # 초기 로딩 여유

    # 1) 처음 몇 번은 중앙 클릭으로 강제 재생 시도
    for i in range(3):
        ok = click_center_like_human(driver)
        print(f"   ▶ 중앙 클릭 시도 {i+1}/3 (성공 여부: {ok})")
        time.sleep(2)

    start = time.time()
    first_state_time = None

    while True:
        state = get_video_state(driver)

        # video 태그를 못 보는 경우 → 일정 시간 버티다가 그냥 고정시간 대기
        if not state.get("has"):
            if first_state_time is None:
                first_state_time = time.time()

            elapsed_state = time.time() - first_state_time

            print("   ⚠ video 태그가 DOM에서 보이지 않습니다. (Panopto 내부 구조일 수 있음)")
            # 60초 동안 계속 못 보면 그냥 fallback
            if elapsed_state > 60:
                print(
                    f"   → DOM 접근 불가로 판단, "
                    f"최소 시청 시간 {FALLBACK_WATCH_SECONDS}초 동안 대기합니다."
                )
                # 여기서는 더 이상 정교한 체크 없이 그냥 잔다.
                time.sleep(FALLBACK_WATCH_SECONDS)
                print("\n✅ Fallback 시간 대기 완료. 다음 강의로 이동합니다.")
                return

            time.sleep(5)
            continue

        # video DOM 접근이 가능한 경우 → 실제 진행률 기반 체크
        current = state.get("current", 0.0)
        total = state.get("total", 0.0)
        ended = state.get("ended", False)
        paused = state.get("paused", False)

        ratio = (current / total) if total > 0 else 0.0
        print(f"    진행 상황: {current:.1f} / {total:.1f}초  ({ratio*100:.1f}%)", end="\r")

        # 재생이 멈춰 있고 거의 안 본 상태면 한 번 더 중앙 클릭
        if paused and current < 5:
            print("\n   ▶ 영상이 멈춰있는 것 같아 중앙 클릭으로 재생 재시도.")
            click_center_like_human(driver)

        if ended or ratio >= min_ratio:
            print("\n✅ 이 강의 영상 재생 완료 (또는 95% 이상 시청).")
            break

        if time.time() - start > timeout_sec:
            print("\n⚠ 타임아웃(지정 시간 초과). 다음 강의로 넘어갑니다.")
            break

        time.sleep(5)


# ============================================================
# 6) "동영상 보기 / Watch VOD" 버튼을 누르고, 영상 완료까지 기다린 뒤 닫는 로직
# ============================================================

def run_all_lectures():
    driver = create_driver()

    try:
        # 시작할 때 한 번 로그인 상태 점검
        ensure_logged_in(driver)

        for idx, page_url in enumerate(LECTURE_PAGES, start=1):
            print(f"\n\n==============================")
            print(f" {idx}번째 강의 진입 : {page_url}")
            print(f"==============================")

            # (1) 강의 상세 페이지 열기
            driver.get(page_url)
            time.sleep(3)

            # 혹시 여기서도 다시 SSO 로그인 페이지로 튕기면 처리
            if "sso.ewha.ac.kr" in driver.current_url.lower():
                print("⚠ 강의 페이지 접속 중 다시 SSO 로그인 요구.")
                print("   브라우저에서 로그인한 뒤, 엔터 눌러줘.")
                input("   >>> 로그인 후 엔터 : ")
                driver.get(page_url)
                time.sleep(3)

            # (2) "동영상 보기" 또는 "Watch VOD" 버튼 찾기
            buttons = driver.find_elements(
                By.XPATH,
                "//button[contains(., '동영상 보기')] | "
                "//a[contains(., '동영상 보기')] | "
                "//button[contains(., 'Watch VOD')] | "
                "//a[contains(., 'Watch VOD')]"
            )

            # 버튼이 없으면, 이 페이지 안에 직접 embed 되어있다고 보고 바로 영상 검사
            if not buttons:
                print("⚠ '동영상 보기' 또는 'Watch VOD' 버튼을 찾지 못했습니다.")
                print("   → 대신 이 페이지에 직접 영상이 embed 되어 있는지 확인합니다.")
                wait_for_video_end(driver, min_ratio=0.95)
                continue

            # 첫 번째 버튼 클릭
            watch_button = buttons[0]
            print("   ▶ '동영상 보기 / Watch VOD' 버튼 클릭")
            watch_button.click()
            time.sleep(5)

            # (3) 새 탭이 열리는 구조라면 마지막 핸들로 전환
            if len(driver.window_handles) > 1:
                driver.switch_to.window(driver.window_handles[-1])

            # (4) 동영상 끝날 때까지 대기
            wait_for_video_end(driver, min_ratio=0.95)

            # (5) 영상 탭 닫고, 원래 강의 목록 탭으로 복귀
            if len(driver.window_handles) > 1:
                driver.close()
                driver.switch_to.window(driver.window_handles[0])

        print("\n🎉 모든 강의 자동 재생 루틴이 종료되었습니다.")

    finally:
        driver.quit()


# ============================================================
# 7) 실행 엔트리 포인트
# ============================================================

if __name__ == "__main__":
    run_all_lectures()