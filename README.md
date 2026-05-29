# CheckServer

PySide6 기반 단독 GUI 프로그램으로 Kali 서버의 결과 파일을 읽어 팀별 취약 상태를 표시합니다.

## 주요 기능

- IP / ID / Password / Base Directory 입력
- `연결 테스트` 버튼으로 SSH 접속 확인
- `새로고침` 버튼으로 원격 결과 재조회
- `aix7.2`, `redhat7.2`, `network` 탭 표시
- 팀별 문제 번호 박스 표시
  - `0` → 연두색, `안전`
  - `1` → 빨간색, `취약`
  - 그 외 → 회색, `오류`

## 프로젝트 구조

- `main.py`: 실행 진입점
- `config.py`: 기본 접속 정보 및 대상 경로
- `ssh_client.py`: Paramiko 기반 SSH/SFTP 연결
- `data_loader.py`: 원격 디렉터리와 파일을 읽어 데이터 구조로 변환
- `ui_main.py`: Qt GUI 화면 및 스레드 기반 새로고침
- `models.py`: 데이터 모델

## 설치

```powershell
cd C:\andy\src\checkserver
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 실행

```powershell
python main.py
```

## 기본 설정

`config.py`의 기본 값은 다음과 같습니다.

- `DEFAULT_HOST = "127.0.0.1"`
- `DEFAULT_USERNAME = "kali"`
- `DEFAULT_PASSWORD = "kali"`
- `DEFAULT_BASE_DIR = "/home/kali/Desktop/CombatSkill"`

GUI에서 필요 시 IP, ID, Password, Base Directory를 바꿔 사용할 수 있습니다.

## 원격 디렉터리 구조 예시

```text
/home/kali/Desktop/CombatSkill/
  aix7.2_src/Result/A-Team/1
  redhat7.2_src/Result/B-Team/2
  network_src/Result/C-Team/3
```

각 번호 파일은 `0` 또는 `1` 값을 포함해야 합니다.

## EXE 생성

```powershell
pip install pyinstaller
pyinstaller --onefile --windowed --name CheckServer main.py
```

생성된 실행 파일은 `dist\CheckServer.exe` 입니다.

## Kali/Linux 빌드

Kali에서 실행 파일을 만들려면 아래 스크립트를 사용합니다.

```bash
bash build_exe.sh
```

이 명령은 필요한 패키지를 설치하고 `dist/CheckServer` 바이너리를 생성합니다.
