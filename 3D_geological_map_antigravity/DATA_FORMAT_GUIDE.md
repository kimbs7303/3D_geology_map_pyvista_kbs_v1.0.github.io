# Data Format Guide

이 문서는 3D 지질도 시각화 프로그램에 필요한 데이터 파일의 포맷을 설명합니다.

## 1. 시추공 좌표 파일 (borehole_coordinates.csv)

각 시추공의 지표면 좌표를 포함합니다.

### 필수 컬럼:
- `borehole_id`: 시추공 ID (문자열, 예: "BH-01", "BH-02", 다른 데이터 파일과 공유)
- `x`: X 좌표 (미터 단위)
- `y`: Y 좌표 (미터 단위)
- `z`: Z 좌표 (elevation, 지표면 고도, 미터 단위)

### 예시:
```csv
borehole_id,x,y,z
BH-01,100.0,100.0,50.0
BH-02,150.0,120.0,52.0
BH-03,200.0,150.0,48.0
...
```

### 참고사항:
- `borehole_id`는 지층 심도 파일(strata_depths.csv)과 단층 심도 파일(fault_depths.csv)의 `borehole_id`와 정확히 일치해야 합니다 (대소문자 구분)
- 최소 3개 이상의 시추공이 필요합니다 (크리깅 보간을 위해)
- `borehole_id`는 문자열 형식이므로 "BH-01", "BH-02" 같은 형식을 사용할 수 있습니다
- 모든 관련 데이터 파일에서 동일한 ID 문자열을 사용해야 합니다

---

## 2. 지층 심도 파일 (strata_depths.csv)

각 시추공에서 발견된 지층의 심도 범위를 포함합니다.

### 필수 컬럼:
- `borehole_id`: 시추공 ID (문자열, borehole_coordinates.csv의 `borehole_id`와 정확히 일치)
- `strata_name`: 지층 이름 (문자열)
- `top_depth`: 지층 상부 심도 (미터 단위, 지표면 기준)
- `bottom_depth`: 지층 하부 심도 (미터 단위, 지표면 기준)

### 예시:
```csv
borehole_id,strata_name,top_depth,bottom_depth
BH-01,Alluvium,0.0,5.0
BH-01,Weathered_Rock,5.0,15.0
BH-01,Fresh_Rock,15.0,30.0
BH-02,Alluvium,0.0,3.0
BH-02,Weathered_Rock,3.0,12.0
BH-02,Fresh_Rock,12.0,25.0
...
```

### 참고사항:
- `top_depth`는 항상 `bottom_depth`보다 작아야 합니다
- 같은 시추공에 여러 지층이 있을 수 있습니다
- 지층은 심도 순서대로 정렬할 필요는 없습니다

---

## 3. 단층 심도 파일 (fault_depths.csv)

각 시추공에서 발견된 단층의 심도 범위를 포함합니다.

### 필수 컬럼:
- `borehole_id`: 시추공 ID (문자열, borehole_coordinates.csv의 `borehole_id`와 정확히 일치)
- `top_depth`: 단층 상부 심도 (미터 단위, 지표면 기준)
- `bottom_depth`: 단층 하부 심도 (미터 단위, 지표면 기준)

### 예시:
```csv
borehole_id,top_depth,bottom_depth
BH-01,10.0,12.0
BH-03,8.0,10.5
BH-06,15.0,16.0
...
```

### 참고사항:
- 모든 시추공에 단층이 있을 필요는 없습니다
- 단층은 진한 붉은색으로 표시됩니다
- `top_depth`는 항상 `bottom_depth`보다 작아야 합니다

---

## 4. 터널 단면 DXF 파일 (tunnel_section.dxf)

터널의 단면 형상을 나타내는 DXF 파일입니다.

### 요구사항:
- DXF 형식 파일 (AutoCAD 호환)
- 단면은 2D 형상으로 표현되어야 합니다
- POINT 엔티티가 터널 시점 및 종점 좌표와 일치해야 합니다

### 지원되는 엔티티:
- LINE: 직선
- ARC: 호
- CIRCLE: 원
- POLYLINE / LWPOLYLINE: 폴리라인 (bulge 지원)
- SPLINE: 스플라인 곡선
- POINT: 점

### 참고사항:
- DXF 파일의 좌표계는 터널 단면의 로컬 좌표계입니다
- 프로그램이 자동으로 터널 시점-종점 축과 직교하는 단면으로 변환합니다

---

## 5. 터널 좌표 파일 (tunnel_coordinates.csv)

터널의 시점과 종점 좌표를 포함합니다.

### 형식 1: point_type 컬럼 사용 (권장)
```csv
point_type,x,y,z
start,534785.74,189392.316,112.258
end,534847.1961,189419.0117,112.754
```

### 형식 2: point_type 없이 (첫 번째 행 = start, 두 번째 행 = end)
```csv
x,y,z
534785.74,189392.316,112.258
534847.1961,189419.0117,112.754
```

### 필수 컬럼:
- `x`: X 좌표 (미터 단위)
- `y`: Y 좌표 (미터 단위)
- `z`: Z 좌표 (elevation, 미터 단위)
- `point_type` (선택): "start" 또는 "end" (없으면 첫 번째 행이 start, 두 번째 행이 end)

### 참고사항:
- CSV 파일이 없으면 `run.py`의 기본값을 사용합니다
- 명령줄 인자로도 전달할 수 있습니다:
  ```bash
  python geological_3d_viz.py --tunnel-start 100.0 100.0 50.0 --tunnel-end 200.0 200.0 45.0
  ```

---

## 데이터 파일 위치

기본적으로 다음 경로에 데이터 파일을 배치하세요:
```
3d geological map/
  └── sample_data/
      ├── borehole_coordinates.csv
      ├── strata_depths.csv
      ├── fault_depths.csv
      ├── tunnel_coordinates.csv
      └── tunnel_section.dxf
```

---

## 샘플 데이터

`sample_data` 폴더에 샘플 데이터 파일이 포함되어 있습니다. 이를 참고하여 자신의 데이터를 준비하세요.

---

## 문제 해결

### CSV 파일 인코딩 문제
- CSV 파일은 UTF-8 또는 ASCII 인코딩을 사용하세요
- Excel에서 저장할 때 "CSV UTF-8" 형식으로 저장하세요

### DXF 파일 로드 오류
- DXF 파일이 올바른 형식인지 확인하세요
- AutoCAD에서 파일을 열어서 확인해보세요
- 필요시 DXF 버전을 변경해보세요 (R2000 이상 권장)

### 좌표계 불일치
- 모든 좌표는 동일한 좌표계를 사용해야 합니다
- 단위는 미터(m)로 통일하세요
