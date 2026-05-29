# CheckServer 프로젝트 개발 명세서

## 1. 프로젝트 개요

### 프로젝트명
`checkserver`

### 프로젝트 경로
Windows 개발 PC 기준:

```text
C:\andy\src\checkserver\
```

### 프로그램 목적
Kali Linux 서버에 SSH로 접속하여 특정 결과 디렉토리의 파일을 읽고, 각 팀별/문제별 취약 여부를 GUI 화면에 표시하는 단독 실행 프로그램을 개발한다.

이 프로그램은 웹 애플리케이션이 아니라 **독립 실행형 GUI 프로그램**으로 만든다.  
권장 기술 스택은 **Python + PySide6(Qt)** 이다.

---

## 2. 실행 환경

### 개발 환경
- OS: Windows 10 또는 Windows 11
- 개발 경로: `C:\andy\src\checkserver\`
- 언어: Python 3.10 이상
- GUI 프레임워크: PySide6 또는 PyQt6
- SSH 접속 라이브러리: Paramiko

### 대상 서버
- Kali Linux
- 프로그램은 Kali 서버에 SSH 접속하여 결과 파일을 읽는다.
- 현재 구조상 “Kali에서 Kali로 접속”하는 형태도 가능해야 한다.

---

## 3. 핵심 요구사항

### 3.1 SSH 접속 정보
프로그램 내부 또는 설정 파일에 아래 변수를 둔다.

```python
HOST = "127.0.0.1"        # 또는 Kali 서버 IP
PORT = 22
USERNAME = "kali"
PASSWORD = "kali"
BASE_DIR = "/home/kali/Desktop/CombatSkill"
```

추후 GUI에서 IP, ID, Password, Base Directory를 입력받을 수 있도록 확장 가능하게 만든다.

---

## 4. 원격 디렉토리 구조

프로그램은 아래 디렉토리 구조를 읽는다.

```text
/home/kali/Desktop/CombatSkill/
├── aix7.2_src/
│   └── Result/
│       ├── A-Team/
│       │   ├── 1
│       │   ├── 2
│       │   ├── 3
│       │   └── ...
│       ├── B-Team/
│       │   ├── 1
│       │   ├── 2
│       │   ├── 3
│       │   └── ...
│       └── ...
│
├── redhat7.2_src/
│   └── Result/
│       ├── A-Team/
│       │   ├── 1
│       │   ├── 2
│       │   └── ...
│       ├── B-Team/
│       │   ├── 1
│       │   ├── 2
│       │   └── ...
│       └── ...
│
└── network_src/
    └── Result/
        ├── A-Team/
        │   ├── 1
        │   ├── 2
        │   └── ...
        ├── B-Team/
        │   ├── 1
        │   ├── 2
        │   └── ...
        └── ...
```

---

## 5. 결과 파일 규칙

각 팀 디렉토리에는 문제 번호 파일이 존재한다.

예:

```text
A-Team/1
A-Team/2
A-Team/3
```

각 파일 내용은 아래 둘 중 하나이다.

| 값 | 의미 | 화면 표시 |
|---|---|---|
| `0` | 안전 | 연두색 박스 |
| `1` | 취약 | 빨간색 계통 박스 |

파일에는 줄바꿈이 있을 수 있으므로 값을 읽을 때 `strip()` 처리한다.

예:

```text
0
```

또는

```text
1
```

---

## 6. 화면 요구사항

### 6.1 전체 화면 구성
GUI는 탭 기반 화면으로 만든다.

권장 구성:

```text
+------------------------------------------------+
| IP [            ] ID [        ] PW [        ]  |
| Base Dir [/home/kali/Desktop/CombatSkill     ] |
| [연결 테스트] [새로고침]                       |
+------------------------------------------------+
| [aix7.2] [redhat7.2] [network]                 |
+------------------------------------------------+
|                                                |
| A-Team                                         |
| [1 안전] [2 취약] [3 안전] ...                |
|                                                |
| B-Team                                         |
| [1 취약] [2 안전] [3 안전] ...                |
|                                                |
+------------------------------------------------+
```

### 6.2 탭 구성
아래 3개 페이지를 탭으로 제공한다.

1. `aix7.2`
2. `redhat7.2`
3. `network`

각 탭은 해당 디렉토리의 Result 하위 팀 정보를 표시한다.

| 탭 이름 | 원격 경로 |
|---|---|
| aix7.2 | `/home/kali/Desktop/CombatSkill/aix7.2_src/Result` |
| redhat7.2 | `/home/kali/Desktop/CombatSkill/redhat7.2_src/Result` |
| network | `/home/kali/Desktop/CombatSkill/network_src/Result` |

---

## 7. 박스 표시 방식

각 문제 번호 파일은 하나의 박스로 표시한다.

### 안전 상태
- 값: `0`
- 텍스트 예: `1 안전`
- 배경색: 연두색 계통
- 예: `#90EE90`

### 취약 상태
- 값: `1`
- 텍스트 예: `1 취약`
- 배경색: 빨간색 계통
- 예: `#FF6B6B`

### 알 수 없음 또는 오류
- 파일 없음, 읽기 실패, 값이 0/1이 아닌 경우
- 텍스트 예: `1 오류`
- 배경색: 회색 또는 노란색
- 예: `#D3D3D3`

---

## 8. 데이터 수집 방식

### 8.1 SSH 접속
Paramiko를 사용한다.

```python
import paramiko

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
client.connect(
    hostname=HOST,
    port=PORT,
    username=USERNAME,
    password=PASSWORD,
    timeout=10,
)
```

### 8.2 디렉토리 목록 조회
원격 명령으로 팀 디렉토리를 확인한다.

```bash
find /home/kali/Desktop/CombatSkill/aix7.2_src/Result -mindepth 1 -maxdepth 1 -type d -printf '%f\n'
```

### 8.3 문제 파일 목록 조회
각 팀 디렉토리에서 번호 파일을 조회한다.

```bash
find /home/kali/Desktop/CombatSkill/aix7.2_src/Result/A-Team -maxdepth 1 -type f -printf '%f\n' | sort -n
```

### 8.4 문제 파일 내용 읽기
각 번호 파일 내용을 읽는다.

```bash
cat /home/kali/Desktop/CombatSkill/aix7.2_src/Result/A-Team/1
```

권장 방식은 SFTP로 파일을 직접 읽는 것이다.

---

## 9. 권장 프로젝트 구조

```text
C:\andy\src\checkserver\
├── README.md
├── requirements.txt
├── main.py
├── config.py
├── ssh_client.py
├── data_loader.py
├── ui_main.py
└── resources/
    └── app.ico
```

---

## 10. 파일별 역할

### `main.py`
프로그램 시작점.

역할:
- QApplication 생성
- MainWindow 실행

### `config.py`
기본 접속 정보와 경로 정보를 보관한다.

예:

```python
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 22
DEFAULT_USERNAME = "kali"
DEFAULT_PASSWORD = "kali"
DEFAULT_BASE_DIR = "/home/kali/Desktop/CombatSkill"

TARGETS = {
    "aix7.2": "aix7.2_src/Result",
    "redhat7.2": "redhat7.2_src/Result",
    "network": "network_src/Result",
}
```

### `ssh_client.py`
SSH/SFTP 접속 담당.

필요 기능:
- connect()
- close()
- list_dirs(path)
- list_files(path)
- read_file(path)
- test_connection()

### `data_loader.py`
원격 디렉토리에서 팀별 문제 결과를 읽어 자료구조로 반환한다.

반환 예:

```python
{
    "aix7.2": {
        "A-Team": {
            "1": "0",
            "2": "1",
            "3": "0"
        },
        "B-Team": {
            "1": "1",
            "2": "0"
        }
    },
    "redhat7.2": {
        "A-Team": {
            "1": "0",
            "2": "0"
        }
    },
    "network": {
        "A-Team": {
            "1": "1"
        }
    }
}
```

### `ui_main.py`
Qt GUI 화면 구성.

필요 기능:
- 접속 정보 입력 영역
- 연결 테스트 버튼
- 새로고침 버튼
- 탭 위젯
- 각 팀별 문제 상태 박스 표시

---

## 11. GUI 구현 상세

### 11.1 MainWindow
`QMainWindow`를 사용한다.

상단에는 접속 정보 입력 영역을 둔다.

필요 위젯:
- `QLineEdit` for IP
- `QLineEdit` for ID
- `QLineEdit` for Password
- `QLineEdit` for Base Directory
- `QPushButton` 연결 테스트
- `QPushButton` 새로고침
- `QTabWidget` 결과 탭

### 11.2 결과 박스
각 문제 결과는 `QLabel` 또는 `QPushButton`으로 표시한다.

예:

```python
label = QLabel("1 안전")
label.setFixedSize(80, 40)
label.setAlignment(Qt.AlignCenter)
label.setStyleSheet("background-color: #90EE90; border: 1px solid #555; border-radius: 6px;")
```

취약 예:

```python
label.setStyleSheet("background-color: #FF6B6B; border: 1px solid #555; border-radius: 6px;")
```

---

## 12. 새로고침 동작

사용자가 `[새로고침]` 버튼을 누르면 다음 순서로 동작한다.

1. IP, ID, Password, Base Directory 값을 GUI에서 읽는다.
2. SSH 접속을 수행한다.
3. `aix7.2_src/Result`, `redhat7.2_src/Result`, `network_src/Result`를 순회한다.
4. 각 Result 하위 팀 디렉토리를 찾는다.
5. 각 팀 디렉토리의 번호 파일을 정렬해서 읽는다.
6. 값이 `0`이면 안전 박스 표시.
7. 값이 `1`이면 취약 박스 표시.
8. 기존 화면을 지우고 최신 정보로 다시 그린다.
9. SSH 접속을 종료한다.

---

## 13. 예외 처리

다음 상황을 처리해야 한다.

| 상황 | 처리 방식 |
|---|---|
| SSH 접속 실패 | 메시지 박스 표시 |
| 비밀번호 오류 | 메시지 박스 표시 |
| 디렉토리 없음 | 해당 탭에 오류 메시지 표시 |
| 팀 디렉토리 없음 | 해당 탭에 “팀 없음” 표시 |
| 번호 파일 읽기 실패 | 회색 오류 박스 표시 |
| 파일 내용이 0/1이 아님 | 회색 오류 박스 표시 |

---

## 14. 정렬 규칙

팀명은 문자열 기준 오름차순 정렬한다.

예:

```text
A-Team
B-Team
C-Team
```

문제 번호 파일은 숫자 기준 오름차순 정렬한다.

예:

```text
1
2
3
10
11
```

문자열 정렬을 사용하면 `1, 10, 2` 순서가 되므로 반드시 숫자 정렬을 적용한다.

---

## 15. requirements.txt

```text
PySide6>=6.6.0
paramiko>=3.4.0
```

---

## 16. 기본 실행 방법

```bash
cd C:\andy\src\checkserver
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

---

## 17. EXE 패키징

PyInstaller를 사용하여 Windows 단독 실행 파일로 만들 수 있다.

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name CheckServer main.py
```

생성 결과:

```text
dist\CheckServer.exe
```

---

## 18. Codex / AI 코딩도구 작업 지시문

아래 요구사항대로 전체 프로젝트를 생성하라.

### 작업 목표
`C:\andy\src\checkserver\` 경로에 Python + PySide6 기반 단독 GUI 프로그램을 생성한다.

### 필수 구현 사항
1. `main.py`, `config.py`, `ssh_client.py`, `data_loader.py`, `ui_main.py`, `requirements.txt`, `README.md` 파일을 생성한다.
2. GUI는 PySide6 기반으로 만든다.
3. SSH 접속은 Paramiko를 사용한다.
4. 사용자는 GUI에서 IP, ID, Password, Base Directory를 입력할 수 있어야 한다.
5. 기본 Base Directory는 `/home/kali/Desktop/CombatSkill` 이다.
6. 아래 세 개 결과 경로를 읽는다.
   - `aix7.2_src/Result`
   - `redhat7.2_src/Result`
   - `network_src/Result`
7. 각 결과 경로는 GUI의 개별 탭으로 표시한다.
8. 각 탭 안에는 팀별 영역을 만든다.
9. 각 팀 영역 안에는 번호 파일별 상태 박스를 만든다.
10. 파일 내용이 `0`이면 “안전”으로 표시하고 연두색 박스로 표시한다.
11. 파일 내용이 `1`이면 “취약”으로 표시하고 빨간색 박스로 표시한다.
12. 파일 내용이 없거나 0/1이 아니면 “오류”로 표시하고 회색 박스로 표시한다.
13. `[연결 테스트]` 버튼을 제공한다.
14. `[새로고침]` 버튼을 제공한다.
15. 새로고침 시 원격 데이터를 다시 읽어 화면을 갱신한다.
16. SSH 접속 실패, 경로 없음, 권한 오류는 메시지 박스로 사용자에게 알려준다.
17. 팀명은 오름차순 정렬한다.
18. 문제 번호는 숫자 기준 오름차순 정렬한다.
19. UI가 멈추지 않도록 가능하면 QThread 또는 worker thread를 사용한다.
20. 처음 버전에서는 기능 완성을 우선하고, 디자인은 단순하게 구현한다.

### 권장 색상
```text
안전: #90EE90
취약: #FF6B6B
오류: #D3D3D3
```

### 완료 기준
프로그램 실행 후 다음이 가능해야 한다.

1. IP, ID, Password, Base Directory 입력
2. 연결 테스트 성공/실패 확인
3. 새로고침 클릭
4. aix7.2 / redhat7.2 / network 탭 표시
5. 각 팀별 문제 결과 박스 표시
6. 0은 안전, 1은 취약으로 색상 구분 표시

---

## 19. 보안 주의사항

- Password를 코드에 고정하지 않는 것이 좋다.
- 초기 개발 시에는 기본값을 둘 수 있으나, 실제 사용 시에는 GUI 입력값을 사용한다.
- 비밀번호 입력창은 `QLineEdit.Password` 모드로 표시한다.
- 로그에 비밀번호를 출력하지 않는다.

---

## 20. 향후 확장 기능

추후 아래 기능을 추가할 수 있다.

1. 자동 새로고침 기능
2. 팀별 총 취약 개수 표시
3. CSV/Excel 저장 기능
4. PDF 보고서 생성
5. 문제 번호 클릭 시 상세 내용 표시
6. 채점 서버와 연동
7. 다중 Kali 서버 지원
8. 설정 파일 저장/불러오기
9. 사용자별 권한 기능
10. 대시보드 형태의 전체 통계 화면
