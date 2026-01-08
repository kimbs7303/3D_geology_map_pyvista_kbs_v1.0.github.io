# Phase 2 완료 상태

## 개요
3차원 지질도 시각화 프로그램의 Phase 2 개발이 완료되었습니다. 이 문서는 Phase 2에서 추가된 모든 기능과 사용 방법을 정리합니다.

## Phase 2에서 추가된 주요 기능

### 1. 고급 레이어 제어
- ✅ **지층별 개별 on/off 기능**
  - 각 지층을 개별적으로 표시/숨김 처리 가능
  - 체크박스에서 "지층: [지층명]" 버튼으로 개별 제어
  
- ✅ **지층 전체 on/off 기능**
  - 모든 지층을 한 번에 표시/숨김 처리
  - 체크박스에서 "지층 전체 (All Strata)" 버튼으로 일괄 제어
  - 개별 지층 상태에 따라 자동으로 전체 버튼 상태 업데이트

### 2. 데이터 입력 개선
- ✅ **터널 좌표 CSV 파일 지원**
  - 터널 시점/종점 좌표를 CSV 파일로 관리
  - 형식 1: `point_type` 컬럼 사용 (start/end 구분)
  - 형식 2: 첫 번째 행 = start, 두 번째 행 = end
  - 파일 경로: `sample_data/tunnel_coordinates.csv`
  - 우선순위: CSV 파일 → fallback 좌표

- ✅ **DXF POINT 기준 단면 변환**
  - DXF 파일의 첫 번째 POINT 엔티티를 기준점으로 사용
  - 단면을 기준점을 원점으로 하는 상대 좌표로 변환
  - tunnel_start/tunnel_end 위치로 이동하여 plot

### 3. 축 스케일 제어
- ✅ **x, y, z 축 스케일 조정 (1:1:1 기본값)**
  - 기본적으로 x, y, z 축을 1:1:1 비율로 설정
  - plot 창 오른쪽에 텍스트 입력 필드 제공
  - 각 축의 스케일을 0.1 ~ 5.0 범위에서 조정 가능
  - 실시간으로 축 범위 업데이트

### 4. 시추공 직경 조정
- ✅ **plot 창에서 시추공 직경 조정**
  - plot 창 오른쪽에 텍스트 입력 필드 제공
  - 직경을 0.01 ~ 10.0m 범위에서 조정 가능
  - 시추공과 단층 직경을 동시에 변경
  - 실시간으로 시추공과 단층 다시 그리기

### 5. 단층대(Fault Zone) 기능
- ✅ **단층대 plot 기능 추가**
  - 시점, 종점 좌표, 폭, 경사각을 입력받아 직육면체 생성
  - 경사각만큼 수평면에서 기울어지도록 적용
  - 복수의 단층대 지원
  - 레이어 on/off 제어 가능

- ✅ **단층대 데이터 형식**
  - CSV 파일 형식: `fault_zone_name,start_x,start_y,start_z,end_x,end_y,end_z,width,dip_angle`
  - 파일 경로: `sample_data/fault_zones.csv`
  - 샘플 데이터 파일 제공

## 파일 구조

```
3d geological map/
├── geological_3d_viz.py    # 메인 시각화 코드 (Phase 2 기능 추가)
├── run.py                  # 실행 스크립트 (단층대 로드 추가)
├── config.py               # 설정 파일 (축 스케일, 단층대 설정 추가)
├── dxf_loader.py           # DXF 파일 로더 (POINT 기준 변환 추가)
├── kriging_interpolation.py # 크리깅 보간 모듈
├── create_sample_dxf.py    # 샘플 DXF 생성 스크립트
├── requirements.txt        # 필요한 패키지 목록
├── install.bat             # 패키지 설치 배치 파일
├── run.bat                 # 실행 배치 파일
├── README.md               # 사용 가이드
├── DATA_FORMAT_GUIDE.md    # 데이터 포맷 상세 가이드
├── PHASE1_COMPLETED.md     # Phase 1 완료 문서
├── PHASE2_COMPLETED.md     # Phase 2 완료 문서 (이 문서)
└── sample_data/            # 샘플 데이터 폴더
    ├── borehole_coordinates.csv
    ├── strata_depths.csv
    ├── fault_depths.csv
    ├── fault_zones.csv      # 단층대 데이터 (신규)
    ├── tunnel_coordinates.csv # 터널 좌표 (신규)
    └── tunnel_section.dxf
```

## 데이터 포맷

### 1. 터널 좌표 파일 (tunnel_coordinates.csv)

#### 형식 1: point_type 컬럼 사용 (권장)
```csv
point_type,x,y,z
start,189392.316,534785.74,112.258
end,189419.0118,534847.1961,112.754
```

#### 형식 2: point_type 없이 (첫 번째 행 = start, 두 번째 행 = end)
```csv
x,y,z
189392.316,534785.74,112.258
189419.0118,534847.1961,112.754
```

### 2. 단층대 파일 (fault_zones.csv)

```csv
fault_zone_name,start_x,start_y,start_z,end_x,end_y,end_z,width,dip_angle
단층대 1,189340.14,534931.87,132.42,189366.01,534893.41,134.53,5.0,30.0
단층대 2,189407.01,534798.71,136.49,189331.85,534814.54,136.63,3.0,45.0
단층대 3,189350.00,534850.00,130.00,189400.00,534900.00,135.00,4.0,25.0
```

**필수 컬럼:**
- `fault_zone_name`: 단층대 이름 (문자열)
- `start_x, start_y, start_z`: 시점 좌표 (미터 단위)
- `end_x, end_y, end_z`: 종점 좌표 (미터 단위)
- `width`: 단층대 폭 (미터 단위)
- `dip_angle`: 경사각 (도, 수평면과의 각도)

## 주요 설정 옵션 (config.py)

### 축 스케일 설정 (신규)
```python
AXIS_SCALE_X = 1.0   # X-axis scale factor (default 1:1)
AXIS_SCALE_Y = 1.0   # Y-axis scale factor (default 1:1)
AXIS_SCALE_Z = 1.0   # Z-axis scale factor (default 1:1)
```

### 단층대 설정 (신규)
```python
FAULT_ZONE_SHOW = True  # Show/hide fault zone layer
FAULT_ZONE_COLOR = '#FF0000'  # Red color
FAULT_ZONE_ALPHA = 0.6  # Transparency
```

## 사용 방법

### 1. 단층대 데이터 로드
`run.py`에서 자동으로 `sample_data/fault_zones.csv` 파일을 로드합니다.
파일이 없으면 단층대 시각화를 건너뜁니다.

### 2. 터널 좌표 파일 사용
`sample_data/tunnel_coordinates.csv` 파일을 생성하면 자동으로 사용됩니다.
파일이 없으면 `run.py`의 fallback 좌표를 사용합니다.

### 3. plot 창에서 조정

#### 축 스케일 조정
- plot 창 오른쪽 상단에 X, Y, Z 스케일 입력 필드
- 원하는 스케일 값을 입력하고 Enter 키 누르기
- 기본값: 1.0 (1:1:1 비율)

#### 시추공 직경 조정
- plot 창 오른쪽에 "Borehole Diameter" 입력 필드
- 원하는 직경 값을 입력하고 Enter 키 누르기
- 기본값: 0.5m
- 범위: 0.01 ~ 10.0m

#### 레이어 제어
- plot 창 왼쪽 하단의 체크박스에서:
  - "지층 전체 (All Strata)": 모든 지층 on/off
  - "지층: [지층명]": 개별 지층 on/off
  - "시추공 (Borehole)": 시추공 on/off
  - "단층 (Fault)": 단층 on/off
  - "단층대 (Fault Zone)": 단층대 on/off (신규)
  - "터널 (Tunnel)": 터널 on/off

## 기술 스택

Phase 1과 동일:
- **Python 3.8+**
- **NumPy**: 수치 계산
- **Matplotlib**: 3D 시각화
- **Pandas**: 데이터 처리
- **SciPy**: 과학 계산
- **ezdxf**: DXF 파일 처리
- **scikit-gstat / pykrige**: 크리깅 보간

## Phase 2에서 해결된 주요 이슈

1. ✅ 지층별 개별 제어 기능 추가
2. ✅ 지층 전체 제어 기능 추가 (무한 루프 문제 해결)
3. ✅ 터널 좌표 CSV 파일 지원
4. ✅ DXF POINT 기준 단면 변환 구현
5. ✅ 축 스케일 1:1:1 기본값 설정 및 조정 기능
6. ✅ 시추공 직경 실시간 조정 기능
7. ✅ 단층대 plot 기능 추가

## Phase 1 대비 개선 사항

### 사용자 편의성
- 지층을 개별적으로 제어할 수 있어 원하는 지층만 선택적으로 볼 수 있음
- 축 스케일을 조정하여 데이터의 비율을 자유롭게 변경 가능
- 시추공 직경을 실시간으로 조정하여 가시성 향상

### 데이터 관리
- 터널 좌표를 CSV 파일로 관리하여 코드 수정 없이 좌표 변경 가능
- 단층대 데이터를 CSV 파일로 관리하여 복수의 단층대를 쉽게 추가/수정 가능

### 시각화 기능
- 단층대를 직육면체로 표시하여 단층의 3차원적 특성을 더 잘 표현
- DXF POINT 기준 변환으로 터널 단면의 정확한 위치 지정 가능

## 다음 단계 (Phase 3 제안)

다음과 같은 기능을 Phase 3에서 추가할 수 있습니다:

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
   - 단층대와 터널 교차점 분석

4. **사용자 인터페이스 개선**
   - GUI 인터페이스 추가
   - 실시간 파라미터 조정 패널 확장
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
- 단층대의 경사각은 수평면과의 각도입니다 (0도 = 수평, 90도 = 수직)

## 문의 및 지원

문제가 발생하거나 질문이 있으시면 이슈를 등록해주세요.
