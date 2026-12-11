# 베이스 컴프레서 넷리스트 (자동 생성)

gen_schematic.py가 만든다. 손으로 고치지 않는다. 값의 근거는
[schematic.md](../docs/schematic.md).

## 부품별 접속

| 지정자 | 값 | 핀=넷 | 비고 |
|---|---|---|---|
| J3 | DC 9~18V 센터 마이너스 | 1=GND, 2=VIN_JACK | 핀 1 센터 = GND, 핀 2 슬리브 = +V |
| FB1 | 600R@100MHz | 1=VIN_JACK, 2=VIN_RAW | 어댑터 선으로 들어오는 고주파와 페달 안 스위칭 잡음(승강압, LT1054, 화면)이 밖으로 나가는 것을 막는다 |
| D15 | SMBJ33CA | 1=VIN_RAW, 2=GND | 양방향 TVS. ±30V에서 도통하지 않고(VBR 최소 36.7V) 꽂는 순간 링잉을 53.3V(U4 절대 최대 62V 아래)로 묶는다 |
| C46 | 100n 50V | 1=VIN_RAW, 2=GND | U4 IN 가까이. 무극성이라 역극성에도 견딘다 |
| U4 | TPS26600PWP | 1=VIN_RAW, 2=VIN_RAW, 3=EFUSE_UV, 4=NC, 5=EFUSE_OV, 6=EFUSE_RTN, 7=NC, 8=EFUSE_RTN, 9=GND, 10=NC, 11=EFUSE_ILIM, 12=EFUSE_DVDT, 13=NC, 14=EFUSE_FLT, 15=VIN_PROT, 16=VIN_PROT, 17=EFUSE_RTN | 역극성 -60V, 과전압·저전압 차단, 전류 제한, 역전류 차단. MODE를 RTN에 붙여 전류 제한 후 자동 재시도. SHDN은 내부 풀업으로 켜짐. RTN을 GND에 붙이면 역극성 보호가 꺼진다(데이터시트 9.3.5.5). FLT는 기동 중과 고장 때 낮아 파워굿으로 U5를 붙잡는다(9.3.5.3) |
| R13 | 820k | 1=VIN_RAW, 2=EFUSE_UV | 문턱 사다리 상. 저전압 켜짐 7.4V |
| R14 | 110k | 1=EFUSE_UV, 2=EFUSE_OV | 문턱 사다리 중 |
| R15 | 47k | 1=EFUSE_OV, 2=EFUSE_RTN | 문턱 사다리 하. 과전압 차단 24.7V, 복귀 22.9V |
| R34 | 8.2k | 1=EFUSE_ILIM, 2=EFUSE_RTN | 전류 제한 1.46A(12/R[kΩ]) |
| C13 | 1.5u 16V | 1=EFUSE_DVDT, 2=EFUSE_RTN | 출력 상승 77V/s. 벌크 3000µF 기준 돌입 약 0.24A |
| C7 | 1500u 35V | 1=VIN_PROT, 2=GND | 벌크. 어댑터가 빠지면 승강압이 이 에너지로 VSYS를 유지한다 |
| C38 | 10u 50V | 1=VIN_PROT, 2=GND | U5 VIN 입력 리플 |
| C39 | 10u 50V | 1=VIN_PROT, 2=GND | U5 VIN 입력 리플 |
| C41 | 100n 50V | 1=VIN_PROT, 2=GND | U5 VIN 핀 바로 옆 |
| R37 | 549k | 1=VIN_PROT, 2=BB_EN | EN/UVLO 상. 켜짐 6.6V, 꺼짐 3.8V(히스테리시스 5µA × R37) |
| R38 | 127k | 1=BB_EN, 2=GND | EN/UVLO 하 |
| R47 | 10k | 1=EFUSE_FLT, 2=BB_EN | U4 FLT가 낮으면 BB_EN이 26V 입력에서도 0.43V라 UVLO 1.20V 아래로 U5가 스위칭하지 않는다. R37이 FLT 풀업을 겸한다 |
| D16 | 1N5819 | 1=BB_EN, 2=GND | 역극성 때 FLT가 음으로 내려가도 BB_EN을 GND 아래 약 0.3V에서 묶는다(EN 절대 최소 -0.3V) |
| U5 | TPS552872 | 1=BB_EN, 2=BB_VCC, 3=NC, 4=NC, 5=GND, 6=BB_FSW, 7=VIN_PROT, 8=BB_SW1, 9=GND, 10=BB_SW2, 11=VSYS, 12=VSYS, 13=VSYS, 14=BB_FB, 15=BB_COMP, 16=NC, 17=GND, 18=BB_VCC, 19=BB_BOOT2, 20=BB_BOOT1, 21=BB_VCC | 승강압. MODE 높음 = 강제 PWM, DITH/SYNC 접지 = 확산 스펙트럼 끔, EXTVCC 높음 = 내부 LDO. ISP·ISN을 VOUT에 붙여 출력 전류 제한을 쓰지 않는다 |
| R39 | 49.9k | 1=BB_FSW, 2=GND | 스위칭 395kHz(1000/(0.05R+35) MHz) |
| C25 | 10u 16V | 1=BB_VCC, 2=GND | 내부 LDO 출력. 4.7µF 이상 |
| C26 | 100n | 1=BB_BOOT1, 2=BB_SW1 | 벅 쪽 부트스트랩 |
| C27 | 100n | 1=BB_BOOT2, 2=BB_SW2 | 부스트 쪽 부트스트랩 |
| L1 | 4.7u | 1=BB_SW1, 2=BB_SW2 | 차폐형, 포화 3A 이상. 입력 4V 부스트에서 최대 2A |
| C42 | 22u 25V | 1=VSYS, 2=GND | 출력. 4개 합쳐 바이어스 뒤 약 50µF |
| C43 | 22u 25V | 1=VSYS, 2=GND | 출력 |
| C44 | 22u 25V | 1=VSYS, 2=GND | 출력 |
| C45 | 22u 25V | 1=VSYS, 2=GND | 출력 |
| R35 | 154k 0.1% | 1=VSYS, 2=BB_FB | 귀환 상. VSYS = 1.2 × (1 + 154/20) = 10.44V |
| R36 | 20k 0.1% | 1=BB_FB, 2=GND | 귀환 하 |
| R44 | 10k | 1=BB_COMP, 2=BB_RC | 보상. 교차 10kHz(데이터시트 식 24) |
| C28 | 56n | 1=BB_RC, 2=GND | 보상 영점(식 25) |
| C29 | 22p | 1=BB_COMP, 2=GND | 보상 고주파 극점(식 26) |
| R16 | 10R | 1=VSYS, 2=VPOS | + 레일 필터. 6mA에서 60mV 강하 |
| C10 | 100u 25V | 1=VPOS, 2=GND | + 레일 필터. 차단 159Hz |
| C17 | 100n | 1=VPOS, 2=GND | U1 핀 8 가까이 |
| U2 | LT1054CP | 8=VSYS, 2=PUMP_P, 3=GND, 4=PUMP_N, 5=VNEG_RAW, 1=NC, 6=NC, 7=NC | 기본 인버터. FB/SHDN·VREF·OSC 개방(전기 특성 주 4). VOUT은 기판 기준이라 GND보다 높아지면 안 된다 |
| C16 | 10u 25V | 1=VSYS, 2=GND | LT1054 입력. 핀 8 가까이, 2µF 이상 |
| C8 | 10u 25V | 1=PUMP_P, 2=PUMP_N | 펌프. + 쪽이 CAP+(핀 2) |
| C9 | 100u 25V | 1=GND, 2=VNEG_RAW | 인버터 출력. + 쪽이 GND |
| Q5 | 2N3904 | 1=VNEG_RAW, 2=Q5_B, 3=VNEG_Q | 그림 30. 부하가 VPOS와 VNEG 사이에 걸려 기동 중 VOUT이 GND 위로 끌려 올라가는 것을 막는다. 에미터가 핀 5 |
| R48 | 10k | 1=Q5_B, 2=GND | 식 11 R1. 베이스 0.93mA로 6mA에서 포화(강제 β 약 7) |
| R11 | 10R | 1=VNEG_Q, 2=VNEG | - 레일 필터. 6mA에서 60mV 강하 |
| C6 | 100u 25V | 1=GND, 2=VNEG | - 레일 필터. + 쪽이 GND. 차단 159Hz |
| C47 | 100n | 1=VNEG, 2=GND | U1 핀 4 가까이 |
| R32 | 3.3R | 1=VSYS, 2=SEED_VIN | VIN 필터. 150mA에서 0.5V 강하 |
| C11 | 100u 35V | 1=SEED_VIN, 2=GND | VIN 필터. 차단 0.5kHz |
| C12 | 100n | 1=SEED_VIN, 2=GND | 핀 39 가까이 |
| R19 | 100k | 1=VIN_PROT, 2=VMON | 입력 감시 분압 상. 30V에서 2.73V |
| R20 | 10k | 1=VMON, 2=GND | 감시 분압 하 |
| C14 | 100n | 1=VMON, 2=GND | 시정수 0.9ms |
| R21 | 1k | 1=VMON, 2=SEED_A5_VMON | ADC 핀 직렬 |
| J1 | IN 6.35mm TS | T=IN_TIP, S=GND |  |
| R1 | 2.2M | 1=IN_A, 2=GND | R_pd. K1 NO 접점 쪽 |
| R2 | 10k | 1=IN_A, 2=IN_B | 입력 클램프 전류 제한 |
| C1 | 100n 필름 | 1=IN_B, 2=IN_C | 입력 커플링. R3와 0.9Hz |
| C24 | 100p C0G 50V | 1=IN_C, 2=GND | RF 필터. R2 10k와 159kHz. 버퍼 입력 핀 가까이. Seed3 Pedal Dev Kit의 100Ω/100pF와 같은 목적 |
| R3 | 1.8M | 1=IN_C, 2=GND | R_bias. R1과 병렬 약 1M |
| U1A | OPA2992 | 3=IN_C, 2=BUF_OUT, 1=BUF_OUT | A: 유니티 버퍼 |
| R4 | 3.9k | 1=BUF_OUT, 2=SEED_AUDIO_IN1 | 패드 직렬. 버퍼 출력이 0V 중심이라 커플링 C가 없다 |
| R5 | 820R | 1=SEED_AUDIO_IN1, 2=GND | 패드 션트. 코덱 5k 포함 -16.3dB |
| C23 | 4.7n | 1=SEED_AUDIO_IN1, 2=GND | 종단. 600Ω과 56kHz |
| C3 | 1u 필름 | 1=SEED_AUDIO_OUT1, 2=OUT_IN | R6와 1.6Hz |
| R6 | 100k | 1=OUT_IN, 2=GND | 출력단 + 입력 바이어스. 모듈 출력 DC 1.65V는 C3가 막는다 |
| U1B | OPA2992 | 5=OUT_IN, 6=FB, 7=U1B_OUT | B: 비반전 +16.2dB |
| U1 전원 | OPA2992 | 8=VPOS, 4=VNEG | 전원 ±10V |
| R7 | 54.9k | 1=U1B_OUT, 2=FB | 피드백. 게인 1 + 54.9k/10k = 6.49. 꼭대기 9.18V가 최악 스윙 한계 9.42V에서 0.25V 떨어진다 |
| R8 | 10k | 1=FB, 2=GND | DC 입력이 0V라 귀환 C가 없다. 입력 오프셋 × 6.49는 C5가 막는다 |
| R9 | 100R | 1=U1B_OUT, 2=OUT_R | 케이블 용량 분리 |
| C5 | 10u 50V 무극성 | 1=OUT_R, 2=OUT_C | 출력 커플링. 양단 DC가 오프셋 수 mV라 무극성. K1 전환 때 DC 계단이 나가지 않게 둔다(T11) |
| R10 | 10k | 1=OUT_C, 2=GND | 방전 R. K1 NO 접점 쪽. C5와 0.1s라 부팅 과도가 1초 안에 가라앉는다 |
| J2 | OUT 6.35mm TS | T=OUT_TIP, S=GND |  |
| K1 | TQ2-9V | A1=K1_A1, A2=K1_COIL, 11=IN_TIP, 12=BYPASS, 14=IN_A, 21=OUT_TIP, 22=BYPASS, 24=OUT_C | 코일 꺼짐 = NC = 트루 바이패스. 11·21 COM, 12·22 NC, 14·24 NO |
| R33 | 100R | 1=VSYS, 2=K1_A1 | VSYS 10.5V를 코일 정격 9V로. 15.5mA에서 1.5V |
| D4 | 1N4148 | 1=K1_A1, 2=K1_FLY | 플라이백. 캐소드가 코일 위쪽 |
| D17 | 1N4744A 15V | 1=K1_COIL, 2=K1_FLY | D4와 애노드끼리 직렬, 캐소드가 Q4 컬렉터. 끌 때 코일 전압을 15V로 받아 다이오드만 둘 때보다 빨리 풀린다. Q4 컬렉터 최대 약 26V(정격 40V) |
| Q4 | 2N3904 | 1=GND, 2=Q4_B, 3=K1_COIL |  |
| R17 | 2.2k | 1=SEED_D0_K1DRV, 2=Q4_B | 베이스 1.2mA |
| R18 | 10k | 1=Q4_B, 2=GND | 리셋 중 K1 해제 |
| U6 | TLV6700DDC | 3=PFAIL_SENSE, 4=GND, 5=VSYS, 2=GND, 1=Q4_B, 6=NC | 전원 감시. VIN_PROT가 문턱 아래면 OUTA가 Q4 베이스를 끌어내려 펌웨어와 상관없이 K1을 놓는다. VDD는 승강압이 붙잡는 VSYS라 어댑터가 빠져도 동작하고, VDD가 꺼지면 OUTA는 낮게 머문다. B 채널 미사용 |
| R45 | 360k | 1=VIN_PROT, 2=PFAIL_SENSE | 감시 분압 상. 하강 7.5V, 복귀 7.6V |
| R46 | 20k | 1=PFAIL_SENSE, 2=GND | 감시 분압 하. 26V에서 핀 1.4V(입력 정격 6.5V) |
| C49 | 10n | 1=PFAIL_SENSE, 2=GND | 감시 입력 잡음 필터. 0.19ms |
| C48 | 100n | 1=VSYS, 2=GND | U6 VDD 가까이 |
| RV1 | B10K Input | 1=SEED_3V3A, 2=SEED_A0_INPUT, 3=GND |  |
| RV2 | B10K Ratio | 1=SEED_3V3A, 2=SEED_A1_RATIO, 3=GND |  |
| RV3 | B10K Att/Rel | 1=SEED_3V3A, 2=SEED_A2_ATTREL, 3=GND |  |
| RV4 | B10K Blend | 1=SEED_3V3A, 2=SEED_A3_BLEND, 3=GND |  |
| RV5 | B10K Output | 1=SEED_3V3A, 2=SEED_A4_OUTPUT, 3=GND |  |
| C18 | 100n | 1=SEED_A0_INPUT, 2=GND |  |
| C19 | 100n | 1=SEED_A1_RATIO, 2=GND |  |
| C20 | 100n | 1=SEED_A2_ATTREL, 2=GND |  |
| C21 | 100n | 1=SEED_A3_BLEND, 2=GND |  |
| C22 | 100n | 1=SEED_A4_OUTPUT, 2=GND |  |
| SW1 | 풋스위치 모멘터리 | 1=SEED_D1_FSW, 2=GND |  |
| R22 | 10k | 1=SEED_3V3D, 2=SEED_D1_FSW | 풀업 |
| C15 | 100n | 1=SEED_D1_FSW, 2=GND | 디바운스 보조 |
| R23 | 470R | 1=SEED_D2_METER1, 2=LED1_A |  |
| D5 | 3mm 미터 1 | 1=GND, 2=LED1_A |  |
| R24 | 470R | 1=SEED_D3_METER2, 2=LED2_A |  |
| D6 | 3mm 미터 2 | 1=GND, 2=LED2_A |  |
| R25 | 470R | 1=SEED_D4_METER3, 2=LED3_A |  |
| D7 | 3mm 미터 3 | 1=GND, 2=LED3_A |  |
| R26 | 470R | 1=SEED_D5_METER4, 2=LED4_A |  |
| D8 | 3mm 미터 4 | 1=GND, 2=LED4_A |  |
| R27 | 470R | 1=SEED_D6_METER5, 2=LED5_A |  |
| D9 | 3mm 미터 5 | 1=GND, 2=LED5_A |  |
| R28 | 470R | 1=SEED_D7_METER6, 2=LED6_A |  |
| D10 | 3mm 미터 6 | 1=GND, 2=LED6_A |  |
| R29 | 470R | 1=SEED_D8_METER7, 2=LED7_A |  |
| D11 | 3mm 미터 7 | 1=GND, 2=LED7_A |  |
| R30 | 470R | 1=SEED_D9_METER8, 2=LED8_A |  |
| D12 | 3mm 미터 8 | 1=GND, 2=LED8_A |  |
| R31 | 470R | 1=SEED_D10_LEDON, 2=LED9_A |  |
| D13 | 3mm 온 | 1=GND, 2=LED9_A |  |
| J4 | Daisy Seed3 2x20 소켓 | 1=SEED_D0_K1DRV, 2=SEED_D1_FSW, 3=SEED_D2_METER1, 4=SEED_D3_METER2, 5=SEED_D4_METER3, 6=SEED_D5_METER4, 7=SEED_D6_METER5, 8=SEED_D7_METER6, 9=SEED_D8_METER7, 10=SEED_D9_METER8, 11=SEED_D10_LEDON, 12=NC, 13=NC, 14=NC, 15=NC, 16=SEED_AUDIO_IN1, 17=NC, 18=SEED_AUDIO_OUT1, 19=NC, 20=GND, 21=SEED_3V3A, 22=SEED_A0_INPUT, 23=SEED_A1_RATIO, 24=SEED_A2_ATTREL, 25=SEED_A3_BLEND, 26=SEED_A4_OUTPUT, 27=SEED_A5_VMON, 28=NC, 29=NC, 30=NC, 31=NC, 32=NC, 33=NC, 34=NC, 35=NC, 36=NC, 37=NC, 38=SEED_3V3D, 39=SEED_VIN, 40=GND | 16 Audio In 1, 18 Audio Out 1, 20 AGND, 21 3V3A, 38 3V3D, 39 VIN, 40 DGND. 12~15(D11~D14)는 비움 |
| PF1 | PWR_FLAG | 1=VIN_RAW |  |
| PF2 | PWR_FLAG | 1=GND |  |
| PF3 | PWR_FLAG | 1=VPOS |  |
| PF5 | PWR_FLAG | 1=VNEG |  |
| PF4 | PWR_FLAG | 1=SEED_3V3A |  |
| PF6 | PWR_FLAG | 1=SEED_3V3D |  |

## 넷별 핀

| 넷 | 핀 |
|---|---|
| BB_BOOT1 | U5.20, C26.1 |
| BB_BOOT2 | U5.19, C27.1 |
| BB_COMP | U5.15, R44.1, C29.1 |
| BB_EN | R37.2, R38.1, R47.2, D16.1, U5.1 |
| BB_FB | U5.14, R35.2, R36.1 |
| BB_FSW | U5.6, R39.1 |
| BB_RC | R44.2, C28.1 |
| BB_SW1 | U5.8, C26.2, L1.1 |
| BB_SW2 | U5.10, C27.2, L1.2 |
| BB_VCC | U5.2, U5.21, U5.18, C25.1 |
| BUF_OUT | U1.2, U1.1, R4.1 |
| BYPASS | K1.12, K1.22 |
| EFUSE_DVDT | U4.12, C13.1 |
| EFUSE_FLT | U4.14, R47.1 |
| EFUSE_ILIM | U4.11, R34.1 |
| EFUSE_OV | U4.5, R14.2, R15.1 |
| EFUSE_RTN | U4.6, U4.17, U4.8, R15.2, R34.2, C13.2 |
| EFUSE_UV | U4.3, R13.2, R14.1 |
| FB | U1.6, R7.2, R8.1 |
| GND | J3.1, D15.2, C46.2, U4.9, C7.2, C38.2, C39.2, C41.2, R38.2, D16.2, U5.5, U5.9, U5.17, R39.2, C25.2, C42.2, C43.2, C44.2, C45.2, R36.2, C28.2, C29.2, C10.2, C17.2, U2.3, C16.2, C9.1, R48.2, C6.1, C47.2, C11.2, C12.2, R20.2, C14.2, J1.S, R1.2, C24.2, R3.2, R5.2, C23.2, R6.2, R8.2, R10.2, J2.S, Q4.1, R18.2, U6.4, U6.2, R46.2, C49.2, C48.2, RV1.3, RV2.3, RV3.3, RV4.3, RV5.3, C18.2, C19.2, C20.2, C21.2, C22.2, SW1.2, C15.2, D5.1, D6.1, D7.1, D8.1, D9.1, D10.1, D11.1, D12.1, D13.1, J4.20, J4.40, PF2.1 |
| IN_A | R1.1, R2.1, K1.14 |
| IN_B | R2.2, C1.1 |
| IN_C | C1.2, C24.1, R3.1, U1.3 |
| IN_TIP | J1.T, K1.11 |
| K1_A1 | K1.A1, R33.2, D4.1 |
| K1_COIL | K1.A2, D17.1, Q4.3 |
| K1_FLY | D4.2, D17.2 |
| LED1_A | R23.2, D5.2 |
| LED2_A | R24.2, D6.2 |
| LED3_A | R25.2, D7.2 |
| LED4_A | R26.2, D8.2 |
| LED5_A | R27.2, D9.2 |
| LED6_A | R28.2, D10.2 |
| LED7_A | R29.2, D11.2 |
| LED8_A | R30.2, D12.2 |
| LED9_A | R31.2, D13.2 |
| OUT_C | C5.2, R10.1, K1.24 |
| OUT_IN | C3.2, R6.1, U1.5 |
| OUT_R | R9.2, C5.1 |
| OUT_TIP | J2.T, K1.21 |
| PFAIL_SENSE | U6.3, R45.2, R46.1, C49.1 |
| PUMP_N | U2.4, C8.2 |
| PUMP_P | U2.2, C8.1 |
| Q4_B | Q4.2, R17.2, R18.1, U6.1 |
| Q5_B | Q5.2, R48.1 |
| SEED_3V3A | RV1.1, RV2.1, RV3.1, RV4.1, RV5.1, J4.21, PF4.1 |
| SEED_3V3D | R22.1, J4.38, PF6.1 |
| SEED_A0_INPUT | RV1.2, C18.1, J4.22 |
| SEED_A1_RATIO | RV2.2, C19.1, J4.23 |
| SEED_A2_ATTREL | RV3.2, C20.1, J4.24 |
| SEED_A3_BLEND | RV4.2, C21.1, J4.25 |
| SEED_A4_OUTPUT | RV5.2, C22.1, J4.26 |
| SEED_A5_VMON | R21.2, J4.27 |
| SEED_AUDIO_IN1 | R4.2, R5.1, C23.1, J4.16 |
| SEED_AUDIO_OUT1 | C3.1, J4.18 |
| SEED_D0_K1DRV | R17.1, J4.1 |
| SEED_D10_LEDON | R31.1, J4.11 |
| SEED_D1_FSW | SW1.1, R22.2, C15.1, J4.2 |
| SEED_D2_METER1 | R23.1, J4.3 |
| SEED_D3_METER2 | R24.1, J4.4 |
| SEED_D4_METER3 | R25.1, J4.5 |
| SEED_D5_METER4 | R26.1, J4.6 |
| SEED_D6_METER5 | R27.1, J4.7 |
| SEED_D7_METER6 | R28.1, J4.8 |
| SEED_D8_METER7 | R29.1, J4.9 |
| SEED_D9_METER8 | R30.1, J4.10 |
| SEED_VIN | R32.2, C11.1, C12.1, J4.39 |
| U1B_OUT | U1.7, R7.1, R9.1 |
| VIN_JACK | J3.2, FB1.1 |
| VIN_PROT | U4.15, U4.16, C7.1, C38.1, C39.1, C41.1, R37.1, U5.7, R19.1, R45.1 |
| VIN_RAW | FB1.2, D15.1, C46.1, U4.1, U4.2, R13.1, PF1.1 |
| VMON | R19.2, R20.1, C14.1, R21.1 |
| VNEG | R11.2, C6.2, C47.1, U1.4, PF5.1 |
| VNEG_Q | Q5.3, R11.1 |
| VNEG_RAW | U2.5, C9.2, Q5.1 |
| VPOS | R16.2, C10.1, C17.1, U1.8, PF3.1 |
| VSYS | U5.11, U5.12, U5.13, C42.1, C43.1, C44.1, C45.1, R35.1, R16.1, U2.8, C16.1, R32.1, R33.1, U6.5, C48.1 |
