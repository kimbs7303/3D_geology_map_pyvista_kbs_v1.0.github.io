# Phase 1 완료 상태

## 개요
3차원 지질도 시각화 프로그램의 Phase 1 개발이 완료되었습니다. 이 문서는 Phase 1에서 구현된 모든 기능과 사용 방법을 정리합니다.

## 구현된 주요 기능

### 1. 3D 지질도 시각화
- ✅ 시추공 좌표를 기반으로 한 3D 지질도 생성
- ✅ 지층 표면의 3D 시각화 (크리깅 보간)
- ✅ 시추공 원기둥 형태 표시 (외곽선만, 투명도 조절 가능)
- ✅ 단층 표시 (진한 붉은색, 불투명)
- ✅ 터널 단면 표시 (DXF 파일 로드)

### 2. 인터랙티브 뷰 제어
- ✅ 마우스로 자유로운 회전 (왼쪽 버튼 드래그)
- ✅ 마우스 휠로 확대/축소
- ✅ 오른쪽 버튼 드래그로 확대/축소
- ✅ 키보드 단축키:
  - `+` 또는 `=` : 확대
  - `-` 또는 `_` : 축소
  - `0` : zoom 리셋

### 3. 레이어 제어
- ✅ 지층 레이어 on/off
- ✅ 시추공 레이어 on/off
- ✅ 단층 레이어 on/off
- ✅ 터널 레이어 on/off
- ✅ plot 화면에서 체크박스 버튼으로 실시간 제어

### 4. 지층 표시 기능
- ✅ 크리깅(Kriging) 기법을 사용한 지층 contour 추정
- ✅ 지층 표면 반투명 색상 채움
- ✅ 지층 contour 라인 표시
- ✅ 지층명칭 라벨 표시 (한글 지원)

### 5. 시추공 표시 기능
- ✅ 원기둥 형태로 시추공 표시
- ✅ 외곽선만 표시 (흐리고 가늘게)
- ✅ 외곽선 밀도 조절 가능 (원기둥 직경 및 해상도 옵션)
- ✅ 시추공 ID 라벨 표시

### 6. 단층 표시 기능
- ✅ 불투명한 진한 붉은색으로 단층 표시
- ✅ 시추공과 동일한 직경 사용

### 7. 터널 표시 기능
- ✅ DXF 파일에서 터널 단면 로드
- ✅ 터널 시점-종점 연결
- ✅ 시점-종점 축과 직교하는 단면 형태로 표시
- ✅ 외곽선만 표시
- ✅ DXF 뒤집힘 자동 수정

### 8. 데이터 처리
- ✅ CSV 파일 자동 인코딩 감지 (UTF-8, CP949, EUC-KR)
- ✅ 한글 데이터 지원
- ✅ borehole_id를 문자형으로 처리 (예: BH-1, BH-2)

## 파일 구조

```
3d geological map/
├── geological_3d_viz.py    # 메인 시각화 코드
├── run.py                  # 간단한 실행 스크립트
├── config.py               # 설정 파일
├── dxf_loader.py           # DXF 파일 로더
├── kriging_interpolation.py # 크리깅 보간 모듈
├── create_sample_dxf.py    # 샘플 DXF 생성 스크립트
├── requirements.txt        # 필요한 패키지 목록
├── install.bat             # 패키지 설치 배치 파일
├── run.bat                 # 실행 배치 파일
├── README.md               # 사용 가이드
├── DATA_FORMAT_GUIDE.md    # 데이터 포맷 상세 가이드
├── PHASE1_COMPLETED.md     # 이 문서
└── sample_data/            # 샘플 데이터 폴더
    ├── borehole_coordinates.csv
    ├── strata_depths.csv
    ├── fault_depths.csv
    └── tunnel_section.dxf
```

## 데이터 포맷

### 1. 시추공 좌표 (borehole_coordinates.csv)
```csv
borehole_id,x,y,z
BH-1,534391.865,189340.143,132.42
BH-2,534893.414,189366.01,134.53
...
```
- `borehole_id`: 시추공 ID (문자열, 예: "BH-1", "BH-2")
- `x`, `y`: X, Y 좌표 (미터 단위)
- `z`: elevation (지표면 고도, 미터 단위)

### 2. 지층 심도 (strata_depths.csv)
```csv
borehole_id,strata_name,top_depth,bottom_depth
BH-1,퇴적층,132.42,125.12
BH-1,풍화암,125.12,123.12
...
```
- `borehole_id`: 시추공 ID (문자열)
- `strata_name`: 지층 이름 (문자열, 한글 지원)
- `top_depth`: 상부 elevation (미터 단위, 이미 elevation 값)
- `bottom_depth`: 하부 elevation (미터 단위, 이미 elevation 값)

### 3. 단층 심도 (fault_depths.csv)
```csv
borehole_id,top_depth,bottom_depth
BH-1,101.9,82.4
BH-2,101,95
...
```
- `borehole_id`: 시추공 ID (문자열)
- `top_depth`: 상부 elevation (미터 단위, 이미 elevation 값)
- `bottom_depth`: 하부 elevation (미터 단위, 이미 elevation 값)

### 4. 터널 좌표
`run.py` 파일에서 설정:
```python
TUNNEL_START = [534391.865, 189340.143, 132.42]  # [x, y, z]
TUNNEL_END = [534893.414, 189366.01, 134.53]    # [x, y, z]
```

### 5. 터널 단면 DXF 파일
- DXF 형식 파일 (AutoCAD 호환)
- 지원 엔티티: LINE, ARC, CIRCLE, POLYLINE, LWPOLYLINE, SPLINE, POINT
- Y 좌표 자동 반전 옵션 제공

## 주요 설정 옵션 (config.py)

### 레이어 표시 제어
```python
STRATA_SHOW = True      # 지층 레이어 표시
BOREHOLE_SHOW = True    # 시추공 레이어 표시
TUNNEL_SHOW = True      # 터널 레이어 표시
FAULT_SHOW = True       # 단층 레이어 표시
```

### 시추공 설정
```python
BOREHOLE_DIAMETER = 0.5        # 원기둥 직경
BOREHOLE_ALPHA = 0.3           # 투명도
BOREHOLE_LINE_WIDTH = 0.5      # 외곽선 두께
BOREHOLE_RESOLUTION = 8        # 원기둥 세그먼트 수 (낮을수록 덜 조밀)
BOREHOLE_SHOW_LABEL = True     # ID 라벨 표시
```

### 단층 설정
```python
FAULT_DIAMETER = 0.5      # 원기둥 직경
FAULT_COLOR = '#8B0000'  # 진한 붉은색
FAULT_ALPHA = 1.0        # 불투명
```

### 지층 설정
```python
STRATA_ALPHA = 0.4              # 투명도
STRATA_SHOW_CONTOUR = True      # contour 라인 표시
STRATA_SHOW_LABEL = True        # 지층명칭 라벨 표시
STRATA_CONTOUR_LEVELS = 5       # contour 레벨 수
STRATA_LABEL_FONTSIZE = 8       # 라벨 폰트 크기
```

### 크리깅 설정
```python
KRIGING_VARIANCE_MODEL = 'spherical'  # 'spherical', 'exponential', 'gaussian'
KRIGING_NLAGS = 6                     # lag 수
KRIGING_RANGE = None                  # 자동 감지
```

### 터널 설정
```python
TUNNEL_LINE_WIDTH = 2.0      # 외곽선 두께
TUNNEL_COLOR = '#333333'     # 색상
TUNNEL_ALPHA = 0.8           # 투명도
TUNNEL_RESOLUTION = 50       # 연결선 해상도
```

### DXF 처리 설정
```python
DXF_SAMPLING_POINTS = 100    # 샘플링 포인트 수
DXF_SPLINE_PRECISION = 0.01  # spline 정밀도
DXF_BULGE_TOLERANCE = 0.001  # 호(bulge) 처리 허용 오차
DXF_FLIP_Y = True            # Y 좌표 반전 (뒤집힘 수정)
```

### 뷰 포인트 설정
```python
VIEW_ELEVATION = 30    # 고도 각도 (도)
VIEW_AZIMUTH = 45      # 방위각 (도)
ZOOM_LEVEL = 1.0       # 확대/축소 레벨
```

### 출력 영역 설정
- 데이터 범위 + 0.5m 마진

## 사용 방법

### 1. 패키지 설치
```bash
install.bat
```
또는
```bash
python -m pip install -r requirements.txt
```

### 2. 실행
```bash
run.bat
```
또는
```bash
python run.py
```

### 3. 레이어 제어
- 화면 왼쪽 하단의 체크박스를 클릭하여 각 레이어를 on/off
- 또는 `config.py`에서 각 레이어의 `SHOW` 옵션을 변경

### 4. 뷰 조작
- **회전**: 마우스 왼쪽 버튼 드래그
- **확대/축소**: 마우스 휠 또는 오른쪽 버튼 드래그
- **이동**: 마우스 오른쪽 버튼 드래그
- **키보드**: `+` 확대, `-` 축소, `0` 리셋

## 기술 스택

- **Python 3.8+**
- **NumPy**: 수치 계산
- **Matplotlib**: 3D 시각화
- **Pandas**: 데이터 처리
- **SciPy**: 과학 계산
- **ezdxf**: DXF 파일 처리
- **scikit-gstat / pykrige**: 크리깅 보간

## 해결된 주요 이슈

1. ✅ DXF 파일 로드 시 LWPOLYLINE 에러 해결
2. ✅ 한글 인코딩 문제 해결 (자동 인코딩 감지)
3. ✅ 한글 폰트 표시 문제 해결
4. ✅ depth 값이 elevation 값으로 처리되도록 수정
5. ✅ DXF 단면 뒤집힘 문제 해결
6. ✅ 크리깅 보간 인자 누락 문제 해결

## 다음 단계 (Phase 2 제안)

다음과 같은 기능을 Phase 2에서 추가할 수 있습니다:

1. **고급 시각화 옵션**
   - 지층별 색상 커스터마이징
   - 등고선(contour) 레벨 세밀 조정
   - 그림자 및 조명 효과

2. **데이터 내보내기**
   - 고해상도 이미지 저장
   - 3D 모델 내보내기 (OBJ, STL 등)
   - 애니메이션 생성

3. **분석 기능**
   - 지층 두께 계산
   - 단층 경사각 계산
   - 터널과 지층 교차점 분석

4. **사용자 인터페이스 개선**
   - GUI 인터페이스 추가
   - 실시간 파라미터 조정 패널
   - 프리셋 뷰 저장/로드

5. **성능 최적화**
   - 대용량 데이터 처리
   - 렌더링 속도 개선
   - 메모리 사용량 최적화

## 참고 사항

- 모든 좌표는 동일한 좌표계를 사용해야 합니다
- 단위는 미터(m)로 통일되어 있습니다
- `top_depth`와 `bottom_depth`는 이미 elevation 값입니다 (지표면에서의 깊이가 아님)
- 최소 3개 이상의 시추공이 필요합니다 (크리깅 보간을 위해)

## 문의 및 지원

문제가 발생하거나 질문이 있으시면 이슈를 등록해주세요.
