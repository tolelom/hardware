# 회로 시뮬레이션 (ngspice)

회로 설계 문서 15절의 근거 파일이다. `ngspice -b <파일>`로 돌리면 `meas` 결과가 표준 출력에 나온다.

부품 값은 테스트벤치에 적지 않는다. `python3 devices/bass-effector/hardware/gen_spice.py`가 `circuit.py`의 BLOCKS에서
`generated/block_<문자>.cir`를 만들고 테스트벤치가 include한다. BLOCKS를 고치면
다시 생성한다. 판정 범위는 `devices/bass-effector/hardware/tests/test_benches.py`에 있다. 모델 카드는 `models.inc`,
op-amp는 `opamp_rr.inc`(동작 모델)·`opamp_rr_noise.inc`(잡음 모델)·`opamp_ti.inc`(TI 모델) 중 하나를 include한다.

| 파일 | 무엇을 보나 | 모델의 한계 |
|---|---|---|
| `rails.cir` | 블록 B ± 전원의 레일 평균, - 레일 리플, 기동 시간, 기동 중 LT1054 VOUT이 GND 위로 올라가는지, C6·C8·C9·C10 극성 | LT1054는 25kHz 스위치 4개로 된 기본 인버터 동작 모델. 한 위상의 온저항 합 13.5Ω은 10mA 손실 0.54V(데이터시트 최대 0.55V)에 맞춘 값. op-amp 부하는 VPOS와 VNEG 사이 3.4kΩ |
| `output_stage.cir` | 블록 E 출력단이 모듈 1Vrms를 받을 때 레일 +10.44V / -10.01V와 최악 +10.26V / -9.67V에서의 스윙 | op-amp는 `opamp_rr.inc`(개루프 1e4, 1kHz 극점, 레일 안쪽 0.25V 제한) |
| `boot.cir` | 전원 투입 뒤 OUT_C(K1 NO 접점 쪽) 잔류 전압이 -60dBu에 닿는 시각 | 레일이 20ms, 모듈 출력 DC가 100ms에 서는 것으로 가정 |
| `cable_ti.cir` | TI OPA2992 모델로 출력단 계단 응답. 케이블 용량 0, 1nF, 4.7nF | TI PSpice 모델(SBOMC15) 필요. 아래 참조 |
| `frequency_response.py` | 커플링·종단·DSP DC 차단·코덱 HPF를 합친 20Hz~20kHz 응답 | 1차 구간 곱. SPICE 불필요 |

TI 모델은 재배포하지 않는다. ti.com의 OPA2992 페이지에서 `sbomc15.zip`을 받아 `opa2992.lib`를 이 폴더의
`vendor/`(git 제외)에 두고, 같은 폴더에 `set ngbehavior=psa` 한 줄의 `.spiceinit`을 만든 뒤 돌린다. 이 모델의
잡음 해석은 ngspice에서 쓰지 않는다. 무잡음 저항을 PSpice 전용 `T_ABS`로 지정해 ngspice에서는 잡음이 수백 배
크게 나온다(2026-09-15 확인). 잡음은 `opamp_rr_noise.inc`를 쓰는 잡음 예산(회로 설계 15.2절)으로 본다.

결과는 회로 설계 문서 15절 표에 있다. 실제 부품 모델(제조사 SPICE)로 바꾸면 값이 달라질 수 있으므로 판정은 2단계 측정(T1, T6, T11, T12)이 한다.
