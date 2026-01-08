# 3D_geology_map_kbs v1.0

3차원 지질도 시각화 프로그램입니다. 시추공 데이터, 지층 정보, 단층 정보, 터널 단면을 통합하여 PyVista 기반의 강력한 3D 인터랙티브 환경을 제공합니다.

**현재 상태: v1.0 릴리스 완료** ✅

## 주요 기능

- **고성능 3D 렌더링**: PyVista 엔진을 통한 매끄러운 3D 시각화
- **실시간 인터랙티브 제어**: 
    - **통합 제어 패널**: 우측 패널에서 직경, 배율, 색상 등을 즉시 조정 가능
    - **그래픽 색상표 (Color Picker)**: 시각적인 색상 선택 및 투명도(Alpha) 동시 조절
    - **뷰 프리셋**: 기본, XY(평면), XZ(정면), YZ(측면) 뷰 즉시 전환
- **데이터 통합 표시**: 
    - **시추공 및 단층**: 원기둥 형태 표시 (직경 실시간 가변)
    - **지층 및 등고선**: 크리깅 보간을 활용한 지층 표면 및 텍스트 라벨 포함 등고선
    - **터널**: DXF 기반 터널 단면 3D 복원
- **사용자 편의성**: 독립적인 레이어 토글(시추공 라벨 별도 제어 등) 및 한글 폰트 완벽 지원

## 설치 방법

### 1. Python 설치 확인
Python 3.8 이상이 설치되어 있어야 합니다.
```bash
python --version
```

### 2. 패키지 설치
`install.bat` 파일을 실행하거나, 수동으로 설치:
```bash
python -m pip install -r requirements.txt
```

## 사용 방법

### 간단한 실행
`run.bat` 파일을 더블클릭하거나:
```bash
python run.py
```

### 고급 사용
```bash
python geological_3d_viz.py \
    --boreholes sample_data/borehole_coordinates.csv \
    --strata sample_data/strata_depths.csv \
    --faults sample_data/fault_depths.csv \
    --tunnel-dxf sample_data/tunnel_section.dxf \
    --tunnel-start 100.0 100.0 50.0 \
    --tunnel-end 200.0 200.0 45.0 \
    --output result.png
```

## 데이터 파일 준비

다음 파일들이 필요합니다:

1. **borehole_coordinates.csv**: 시추공 좌표
2. **strata_depths.csv**: 지층 심도 정보
3. **fault_depths.csv**: 단층 심도 정보
4. **tunnel_section.dxf**: 터널 단면 DXF 파일

자세한 데이터 포맷은 `DATA_FORMAT_GUIDE.md`를 참조하세요.

## 설정 조정

`config.py` 파일에서 다음 설정을 조정할 수 있습니다:

### 레이어 표시 제어
- **지층 레이어**: `STRATA_SHOW = True/False` - 지층 표면 표시 on/off
- **시추공 레이어**: `BOREHOLE_SHOW = True/False` - 시추공 표시 on/off
- **터널 레이어**: `TUNNEL_SHOW = True/False` - 터널 표시 on/off
- **단층 레이어**: `FAULT_SHOW = True/False` - 단층 표시 on/off

### 기타 설정
- **뷰 포인트**: `VIEW_ELEVATION`, `VIEW_AZIMUTH`, `ZOOM_LEVEL`
- **시추공 표시**: `BOREHOLE_DIAMETER`, `BOREHOLE_ALPHA`, `BOREHOLE_RESOLUTION`
- **단층 표시**: `FAULT_DIAMETER`, `FAULT_COLOR`, `FAULT_ALPHA`
- **지층 표시**: `STRATA_ALPHA`, `STRATA_COLORS`
- **크리깅 설정**: `KRIGING_VARIANCE_MODEL`, `KRIGING_NLAGS`
- **터널 표시**: `TUNNEL_LINE_WIDTH`, `TUNNEL_COLOR`
- **DXF 처리**: `DXF_SAMPLING_POINTS`, `DXF_SPLINE_PRECISION`, `DXF_BULGE_TOLERANCE`

## 파일 구조

```
3d geological map/
├── geological_3d_viz.py    # 메인 시각화 코드
├── run.py                  # 간단한 실행 스크립트
├── config.py               # 설정 파일
├── dxf_loader.py           # DXF 파일 로더
├── kriging_interpolation.py # 크리깅 보간 모듈
├── requirements.txt        # 필요한 패키지 목록
├── install.bat             # 패키지 설치 배치 파일
├── run.bat                 # 실행 배치 파일
├── README.md               # 이 파일
├── DATA_FORMAT_GUIDE.md    # 데이터 포맷 가이드
└── sample_data/            # 샘플 데이터 폴더
    ├── borehole_coordinates.csv
    ├── strata_depths.csv
    ├── fault_depths.csv
    └── tunnel_section.dxf
```

## 인터랙티브 조작

시각화 창에서:
- **회전**: 마우스 왼쪽 버튼으로 드래그
- **확대/축소**: 마우스 휠 스크롤
- **이동**: 마우스 오른쪽 버튼으로 드래그

## 문제 해결

### 패키지 설치 오류
- Python 경로가 올바르게 설정되어 있는지 확인
- `python -m pip` 명령을 사용하세요

### DXF 파일 로드 오류
- DXF 파일이 올바른 형식인지 확인
- `config.py`에서 DXF 처리 옵션을 조정해보세요

### 메모리 부족
- `config.py`에서 그리드 해상도를 낮추세요
- 샘플링 포인트 수를 줄이세요

## 라이선스

이 프로젝트는 자유롭게 사용할 수 있습니다.

## 문의

문제가 발생하거나 질문이 있으시면 이슈를 등록해주세요.
