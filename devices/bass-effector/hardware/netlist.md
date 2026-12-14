# 베이스 멀티 이펙터 넷리스트 (자동 생성)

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
| C37 | 1500u 35V | 1=VIN_PROT, 2=GND | C7과 병렬, 합계 3000µF. 부하(VSYS 약 3.7W, 승강압 효율 85%로 입력 약 4.4W)에서 어댑터를 뽑으면 U6 문턱(편차 끝 7.2V)부터 승강압이 멈추는 4.4V까지 전해 -20%에서도 약 8.9ms. K1 릴리즈 최대 3ms + 여유 3ms를 넘긴다. 높이 25mm 이하 품번을 고르고 풋스위치 아래를 피해 놓는다 |
| C38 | 10u 50V | 1=VIN_PROT, 2=GND | U5 VIN 입력 리플 |
| C39 | 10u 50V | 1=VIN_PROT, 2=GND | U5 VIN 입력 리플 |
| C41 | 100n 50V | 1=VIN_PROT, 2=GND | U5 VIN 핀 바로 옆 |
| R37 | 549k | 1=VIN_PROT, 2=BB_EN | EN/UVLO 상. 켜짐 6.6V, 꺼짐 3.8V(히스테리시스 5µA × R37) |
| R38 | 127k | 1=BB_EN, 2=GND | EN/UVLO 하 |
| R47 | 24.9k | 1=BB_EN, 2=BB_EN_PULL | U4 FLT가 낮으면 D16을 거쳐 BB_EN을 끌어내린다. 입력 18.9V, 0°C에서 1.08V라 UVLO 하한 1.20V 아래. R37이 FLT 풀업을 겸한다 |
| D16 | 1N4148 | 1=EFUSE_FLT, 2=BB_EN_PULL | 캐소드가 FLT. 역극성에서 FLT가 음으로 끌려도 BB_EN으로 넘기지 않는다 |
| C114 | 5.6u 16V | 1=BB_EN, 2=GND | 어댑터가 빠져 FLT가 낮아져도 BB_EN이 R47·C114로 천천히 내려가 U5가 K1이 풀릴 때까지 돈다. 기동 때는 FLT가 풀린 뒤 U5 켜짐을 9V 입력에서 약 0.7초 늦춘다 |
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
| R21 | 1k | 1=VMON, 2=SEED_D20_VMON_ADC | ADC 핀 직렬 |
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
| K1 | TQ2-9V | A1=K1_A1, A2=K1_COIL, 11=IN_TIP, 12=BYPASS, 14=IN_A, 21=OUT_TIP, 22=BYPASS, 24=OUT_C | 코일 꺼짐 = NC = 트루 바이패스. 11·21 COM, 12·22 NC, 14·24 NO |
| R33 | 100R | 1=VSYS, 2=K1_A1 | VSYS 10.5V를 코일 정격 9V로. 15.5mA에서 1.5V |
| D4 | 1N4148 | 1=K1_A1, 2=K1_FLY | 플라이백. 캐소드가 코일 위쪽 |
| D17 | 1N4744A 15V | 1=K1_COIL, 2=K1_FLY | D4와 애노드끼리 직렬, 캐소드가 Q4 컬렉터. 끌 때 코일 전압을 15V로 받아 다이오드만 둘 때보다 빨리 풀린다. Q4 컬렉터 최대 약 26V(정격 40V) |
| Q4 | 2N3904 | 1=GND, 2=Q4_B, 3=K1_COIL |  |
| R17 | 2.2k | 1=SEED_D0_K1_DRIVE, 2=Q4_B | 베이스 1.2mA |
| R18 | 10k | 1=Q4_B, 2=GND | 리셋 중 K1 해제 |
| U6 | TLV6700DDC | 3=PFAIL_SENSE, 4=GND, 5=VSYS, 2=GND, 1=Q4_B, 6=NC | 전원 감시. VIN_PROT가 문턱 아래면 OUTA가 Q4 베이스를 끌어내려 펌웨어와 상관없이 K1을 놓는다. VDD는 승강압이 붙잡는 VSYS라 어댑터가 빠져도 동작하고, VDD가 꺼지면 OUTA는 낮게 머문다. B 채널 미사용 |
| R45 | 360k | 1=VIN_PROT, 2=PFAIL_SENSE | 감시 분압 상. 하강 7.5V, 복귀 7.6V |
| R46 | 20k | 1=PFAIL_SENSE, 2=GND | 감시 분압 하. 26V에서 핀 1.4V(입력 정격 6.5V) |
| C49 | 10n | 1=PFAIL_SENSE, 2=GND | 감시 입력 잡음 필터. 0.19ms |
| C48 | 100n | 1=VSYS, 2=GND | U6 VDD 가까이 |
| J4 | Daisy Seed3 2x20 소켓 | 1=SEED_D0_K1_DRIVE, 2=SEED_D1_SDMMC1_D3, 3=SEED_D2_SDMMC1_D2, 4=SEED_D3_SDMMC1_D1, 5=SEED_D4_SDMMC1_D0, 6=SEED_D5_SDMMC1_CMD, 7=SEED_D6_SDMMC1_CK, 8=SEED_D7_SPI1_NSS, 9=SEED_D8_SPI1_SCK, 10=NC, 11=SEED_D10_SPI1_MOSI, 12=SEED_D11_I2C1_SCL, 13=SEED_D12_I2C1_SDA, 14=SEED_D13_USART1_TX, 15=SEED_D14_USART1_RX, 16=SEED_AUDIO_IN1, 17=NC, 18=SEED_AUDIO_OUT1, 19=SEED_AUDIO_OUT2, 20=GND, 21=SEED_3V3A, 22=SEED_D15_EXP_ADC, 23=SEED_D16_DISPLAY_BL_PWM, 24=SEED_D17_DISPLAY_DC, 25=SEED_D18_DISPLAY_RST, 26=SEED_D19_MCP_INT_A, 27=SEED_D20_VMON_ADC, 28=SEED_D21_MCP_INT_B, 29=SEED_D22_FS1, 30=SEED_D23_FS2, 31=SEED_D24_FS3, 32=SEED_D25_LED1, 33=SEED_D26_LED2, 34=SEED_D27_LED3, 35=SEED_D28_EXP_RING_ADC, 36=NC, 37=NC, 38=SEED_3V3D, 39=SEED_VIN, 40=GND | 핀 번호는 Seed3 데이터시트 v2.1.0 표 2 물리 핀. 배정은 pinmap.PLATFORM. 17 Audio In 2, D9·D29·D30은 비움. 38 3V3D는 MIDI 회로 전원 |
| J10 | MIDI IN 3.5mm TRS | T=MIDI_IN_SINK, R=MIDI_IN_SRC, S=NC | RP-054: 팁 = DIN 5(싱크), 링 = DIN 4(소스), 슬리브 = DIN 2(실드). 수신 쪽 실드는 접지하지 않는다 |
| R40 | 220R | 1=MIDI_IN_SRC, 2=OPTO_A | CA-033 그림 2 RB |
| D30 | 1N4148 | 1=OPTO_A, 2=MIDI_IN_SINK | CA-033 그림 2 D1(1N914). LED 역병렬, 역전압 보호 |
| U11 | H11L1 | 1=OPTO_A, 2=MIDI_IN_SINK, 3=NC, 4=SEED_D14_USART1_RX, 5=GND, 6=SEED_3V3D | H11L1M 데이터시트: VCC 3~15V, IF(on) 최대 1.6mA. 1 애노드, 2 캐소드, 4 출력(오픈 컬렉터), 5 GND, 6 VCC. Daisy Pod Rev5와 같은 계열 |
| R41 | 270R | 1=SEED_3V3D, 2=SEED_D14_USART1_RX | 출력 풀업. Daisy Pod Rev5 R64와 같은 값 |
| C40 | 100n | 1=SEED_3V3D, 2=GND | U11 핀 6 가까이 |
| J11 | MIDI OUT 3.5mm TRS | T=MIDI_OUT_SINK, R=MIDI_OUT_SRC, S=GND | RP-054. 송신 쪽 실드는 접지 |
| R42 | 33R 0.5W | 1=3V3_AUX, 2=MIDI_OUT_SRC | CA-033 그림 1 RA, 3.3V ±5% 값. TS 플러그가 링을 GND에 붙이면 100mA(0.33W)가 흐르므로 Seed3 3V3D가 아니라 2A 보조 레일에서 받는다 |
| R43 | 10R | 1=SEED_D13_USART1_TX, 2=MIDI_OUT_SINK | CA-033 그림 1 RC, 3.3V ±5% 값 |
| J12 | EXP 6.35mm TRS | T=EXP_TIP, R=EXP_RING, S=GND | 팁 와이퍼, 링 기준, 슬리브 GND |
| R50 | 10k | 1=SEED_3V3A, 2=EXP_RING | 링 기준 직렬. 꽂힌 페달의 최대값을 R/(R+10k)로 낮춰 뺀 상태(전체 눈금)와 구분한다. R51과 병렬 9.09k라 10k 페달 52.4%, 100k 91.7%, 250k 96.5%, 250k +20% 97.1%(문턱 98%) |
| R51 | 100k | 1=SEED_3V3A, 2=EXP_TIP | 팁 풀업. 뺐을 때 ADC가 전체 눈금 = 꽂힘 감지 |
| R52 | 10k | 1=EXP_TIP, 2=SEED_D15_EXP_ADC | ADC 직렬. OUT 케이블(피크 ±9.2V)을 잘못 꽂아도 D18 전류 0.6mA, 음 주입 -0.92mA(핀 한계 -5mA) |
| D18 | 1N5711 | 1=SEED_3V3A, 2=SEED_D15_EXP_ADC | 양 클램프. STM32 핀은 양 주입 불가, 4.0V 최대. 3V3A 3.4V + VF 최대 0.41V(1mA) = 3.81V |
| C50 | 100n | 1=SEED_D15_EXP_ADC, 2=GND | R52와 160Hz |
| R59 | 10k | 1=EXP_RING, 2=SEED_D28_EXP_RING_ADC | 링 감지 ADC 직렬. 2버튼 풋스위치(팁–슬리브 1번, 링–슬리브 2번, Boss FS-6 방식)의 2번을 읽는다. 링 전압으로 꽂힌 것을 구분: 익스프레션 페달이면 R/(R+10k)로 일정(10k 50%, 250k 96%), 풋스위치면 떼면 100%·밟으면 0%, 아무것도 없으면 100% |
| D19 | 1N5711 | 1=SEED_3V3A, 2=SEED_D28_EXP_RING_ADC | 양 클램프. D18과 같다 |
| C53 | 100n | 1=SEED_D28_EXP_RING_ADC, 2=GND | R59와 160Hz |
| J13 | microSD 푸시푸시 소켓 | 1=SEED_D2_SDMMC1_D2, 2=SEED_D1_SDMMC1_D3, 3=SEED_D5_SDMMC1_CMD, 4=3V3_AUX, 5=SD_CLK, 6=GND, 7=SEED_D4_SDMMC1_D0, 8=SEED_D3_SDMMC1_D1, 9=GND | SD 물리 계층 규격: CMD·DAT 풀업 필요, CLK는 풀업 없음 |
| R53 | 33R | 1=SEED_D6_SDMMC1_CK, 2=SD_CLK | CLK 직렬. 반사 완화 |
| R54 | 47k | 1=3V3_AUX, 2=SEED_D5_SDMMC1_CMD | 풀업 |
| R55 | 47k | 1=3V3_AUX, 2=SEED_D4_SDMMC1_D0 | 풀업 |
| R56 | 47k | 1=3V3_AUX, 2=SEED_D3_SDMMC1_D1 | 풀업 |
| R57 | 47k | 1=3V3_AUX, 2=SEED_D2_SDMMC1_D2 | 풀업 |
| R58 | 47k | 1=3V3_AUX, 2=SEED_D1_SDMMC1_D3 | 풀업 |
| C51 | 100n | 1=3V3_AUX, 2=GND | 소켓 VDD 가까이 |
| C52 | 10u | 1=3V3_AUX, 2=GND | 삽입 순간 돌입 전류 |
| J2 | OUT 6.35mm TRS | T=OUT_TIP, R=OUT2_TIP, S=GND | 링 = 스테레오 자리. 모노 TS 플러그는 링을 GND에 붙이므로 R70 100Ω이 단락 전류를 막는다 |
| C70 | 1u 필름 | 1=SEED_AUDIO_OUT2, 2=OUT2_IN | DNP(자리만). C3와 같음 |
| R71 | 100k | 1=OUT2_IN, 2=GND | DNP(자리만). R6와 같음 |
| U3A | OPA2992 | 3=OUT2_IN, 2=OUT2_FB, 1=U3A_OUT | DNP(자리만). U1B와 같음 |
| U3B | OPA2992 | 5=GND, 6=U3B_OUT, 7=U3B_OUT | DNP(자리만). 안 쓰는 반쪽. 버퍼로 GND에 묶는다 |
| U3 전원 | OPA2992 | 8=VPOS, 4=VNEG | DNP(자리만). 전원 ±10V |
| R72 | 54.9k | 1=U3A_OUT, 2=OUT2_FB | DNP(자리만). R7과 같음 |
| R73 | 10k | 1=OUT2_FB, 2=GND | DNP(자리만). R8과 같음 |
| R70 | 100R | 1=U3A_OUT, 2=OUT2_R | DNP(자리만). R9와 같음 |
| C72 | 10u 50V 무극성 | 1=OUT2_R, 2=OUT2_TIP | DNP(자리만). C5와 같음. 바이패스 때도 링은 K1을 거치지 않는다 |
| R74 | 10k | 1=OUT2_TIP, 2=GND | DNP(자리만). R10과 같음 |
| J20 | 2x10 2.54mm | 1=VSYS, 2=GND, 3=3V3_AUX, 4=GND, 5=SEED_D8_SPI1_SCK, 6=SEED_D10_SPI1_MOSI, 7=SEED_D7_SPI1_NSS, 8=SEED_D17_DISPLAY_DC, 9=SEED_D18_DISPLAY_RST, 10=SEED_D16_DISPLAY_BL_PWM, 11=SEED_D11_I2C1_SCL, 12=SEED_D12_I2C1_SDA, 13=SEED_D19_MCP_INT_A, 14=SEED_D21_MCP_INT_B, 15=SEED_D22_FS1, 16=SEED_D23_FS2, 17=SEED_D24_FS3, 18=SEED_D25_LED1, 19=SEED_D26_LED2, 20=SEED_D27_LED3 | 조작부 J21과 1:1. 접지는 이 헤더 한 곳에서만 잇는다 |
| PF1 | PWR_FLAG | 1=VIN_RAW |  |
| PF2 | PWR_FLAG | 1=GND |  |
| PF3 | PWR_FLAG | 1=VPOS |  |
| PF5 | PWR_FLAG | 1=VNEG |  |
| PF4 | PWR_FLAG | 1=SEED_3V3A |  |
| PF6 | PWR_FLAG | 1=SEED_3V3D |  |
| J21 | 2x10 2.54mm | 1=VSYS, 2=GND, 3=3V3_AUX, 4=GND, 5=SEED_D8_SPI1_SCK, 6=SEED_D10_SPI1_MOSI, 7=SEED_D7_SPI1_NSS, 8=SEED_D17_DISPLAY_DC, 9=SEED_D18_DISPLAY_RST, 10=SEED_D16_DISPLAY_BL_PWM, 11=SEED_D11_I2C1_SCL, 12=SEED_D12_I2C1_SDA, 13=SEED_D19_MCP_INT_A, 14=SEED_D21_MCP_INT_B, 15=SEED_D22_FS1, 16=SEED_D23_FS2, 17=SEED_D24_FS3, 18=SEED_D25_LED1, 19=SEED_D26_LED2, 20=SEED_D27_LED3 | 메인 J20과 1:1 |
| FB3 | 600R@100MHz 1A | 1=VSYS, 2=BUCK_VIN | 입력 파이 필터. 강압기 입력 리플과 백라이트 PWM 전류가 VSYS를 타고 메인 기판 아날로그단으로 가지 않게 한다 |
| C36 | 47u 25V | 1=VSYS, 2=GND | 파이 필터 J21 쪽 |
| U10 | TPS562208 | 1=GND, 2=BUCK_SW, 3=BUCK_VIN, 4=BUCK_FB, 5=BUCK_EN, 6=BUCK_BST | VIN 4.5~17V, 2A, 580kHz, 강제 연속 모드(FCCM). 경부하에서도 주파수가 오디오 대역으로 내려가지 않는다. TPS562201과 핀 호환, 같은 데이터시트(SLVSD91D). 심볼은 핀 배치가 같은 TPS562200 |
| C30 | 10u 25V | 1=BUCK_VIN, 2=GND | 입력. 7.2.2.4절: 10µF 이상, 최대 VIN 이상 정격 |
| C31 | 100n 25V | 1=BUCK_VIN, 2=GND | U10 핀 3 바로 옆 |
| R80 | 100k | 1=BUCK_VIN, 2=BUCK_EN | EN을 VIN 쪽으로. EN 절대 최대 19V |
| C32 | 100n | 1=BUCK_BST, 2=BUCK_SW | 부트스트랩. 7.2.2.5절 |
| L10 | 3.3u | 1=BUCK_SW, 2=3V3_BUCK | 표 7-2: 3.3V 출력 3.3µH(최대 4.7µH). 포화 3A 이상 |
| C33 | 22u 10V | 1=3V3_BUCK, 2=GND | 출력. 표 7-2 20~68µF |
| C34 | 22u 10V | 1=3V3_BUCK, 2=GND | 출력. C33과 합 44µF |
| R81 | 33.2k 1% | 1=3V3_BUCK, 2=BUCK_FB | 표 7-2 R1. 0.768 × (1 + 33.2/10) = 3.32V |
| R82 | 10k 1% | 1=BUCK_FB, 2=GND | 표 7-2 R2 |
| FB2 | 600R@100MHz 1A | 1=3V3_BUCK, 2=3V3_AUX | 스위칭 잡음을 조작부 안에 가둔다. 정격 1A 이상 |
| C35 | 10u 10V | 1=3V3_AUX, 2=GND | 페라이트 뒤 |
| PF7 | PWR_FLAG | 1=3V3_AUX |  |
| PF8 | PWR_FLAG | 1=BUCK_VIN |  |
| J22 | 화면 모듈 신호 헤더 2.54mm 8핀 | 1=GND, 2=3V3_AUX, 3=SEED_D8_SPI1_SCK, 4=SEED_D10_SPI1_MOSI, 5=SEED_D18_DISPLAY_RST, 6=SEED_D17_DISPLAY_DC, 7=SEED_D7_SPI1_NSS, 8=DISPLAY_BLK | 데이터시트 2절: 1 GND, 2 VDD(2.5~3.6V), 3 SCL, 4 SDA, 5 RST, 6 DC, 7 CS, 8 BLK. 4선 SPI 전용. 도면 V01: 모듈 기판 아래 변 1~8, 2.54mm |
| J23 | 화면 모듈 지지 헤더 2.54mm 8핀 | 1=NC, 2=NC, 3=NC, 4=NC, 5=NC, 6=NC, 7=NC, 8=NC | 모듈 9~16핀(위 변, 모두 NC). 기구 지지용. 장착 구멍 4개는 중심 간격 80.44 × 60.66mm |
| R60 | 100R | 1=SEED_D16_DISPLAY_BL_PWM, 2=DISPLAY_BLK | BLK 직렬. BLK는 모듈 기판 위 승압 LED 구동기의 제어 입력이다(도면 V01: 헤더 전원은 VDD 3.3V뿐, LED는 6직렬 2병렬 17.1~19.8V). 극성·풀업·허용 PWM 주파수는 실물 확인 |
| R61 | 100k | 1=DISPLAY_BLK, 2=GND | 부팅 중 백라이트 꺼짐 |
| C60 | 10u 10V | 1=3V3_AUX, 2=GND | 백라이트 LED 6직렬 2병렬, VF 19.2V 40mA. 3.3V 쪽 약 0.27A(승압 효율 85% 가정) |
| C61 | 100n | 1=3V3_AUX, 2=GND | J22 핀 2 가까이 |
| U20 | MCP23017-E/SO | 1=ENC3_A, 2=ENC3_B, 3=ENC3_SW, 4=ENC4_A, 5=ENC4_B, 6=ENC4_SW, 7=NC, 8=NC, 9=3V3_AUX, 10=GND, 11=NC, 12=SEED_D11_I2C1_SCL, 13=SEED_D12_I2C1_SDA, 14=NC, 15=GND, 16=GND, 17=GND, 18=U20_RESET, 19=NC, 20=SEED_D19_MCP_INT_A, 21=ENC1_A, 22=ENC1_B, 23=ENC1_SW, 24=ENC2_A, 25=ENC2_B, 26=ENC2_SW, 27=NC, 28=NC | I2C 0x20. 데이터시트 DS20001952C 표 2-1 핀. INTA에 두 포트를 묶는다(IOCON.MIRROR). 누름 입력은 내부 풀업(GPPU) |
| R98 | 10k | 1=3V3_AUX, 2=U20_RESET | RESET 풀업 |
| C93 | 100n | 1=3V3_AUX, 2=GND | U20 핀 9 가까이 |
| U21 | MCP23017-E/SO | 1=NAV_A, 2=NAV_B, 3=NAV_SW, 4=NC, 5=NC, 6=NC, 7=NC, 8=NC, 9=3V3_AUX, 10=GND, 11=NC, 12=SEED_D11_I2C1_SCL, 13=SEED_D12_I2C1_SDA, 14=NC, 15=3V3_AUX, 16=GND, 17=GND, 18=U21_RESET, 19=NC, 20=SEED_D21_MCP_INT_B, 21=ENC5_A, 22=ENC5_B, 23=ENC5_SW, 24=ENC6_A, 25=ENC6_B, 26=ENC6_SW, 27=NC, 28=NC | I2C 0x21. 데이터시트 DS20001952C 표 2-1 핀. INTA에 두 포트를 묶는다(IOCON.MIRROR). 누름 입력은 내부 풀업(GPPU) |
| R99 | 10k | 1=3V3_AUX, 2=U21_RESET | RESET 풀업 |
| C94 | 100n | 1=3V3_AUX, 2=GND | U21 핀 9 가까이 |
| R96 | 4.7k | 1=3V3_AUX, 2=SEED_D11_I2C1_SCL | I2C 풀업 |
| R97 | 4.7k | 1=3V3_AUX, 2=SEED_D12_I2C1_SDA | I2C 풀업 |
| SW20 | EC11E 누름 ENC1 | A=ENC1_A_RAW, B=ENC1_B_RAW, C=GND, S1=ENC1_SW, S2=GND | ALPS EC11E: A·C·B 한쪽, 스위치 두 핀 반대쪽. 무한 회전으로 쓴다 |
| R100 | 10k | 1=3V3_AUX, 2=ENC1_A_RAW | ALPS 권장 필터 풀업 |
| R101 | 10k | 1=ENC1_A_RAW, 2=ENC1_A | ALPS 권장 필터 직렬 |
| C100 | 10n | 1=ENC1_A, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| R102 | 10k | 1=3V3_AUX, 2=ENC1_B_RAW | ALPS 권장 필터 풀업 |
| R103 | 10k | 1=ENC1_B_RAW, 2=ENC1_B | ALPS 권장 필터 직렬 |
| C101 | 10n | 1=ENC1_B, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| SW21 | EC11E 누름 ENC2 | A=ENC2_A_RAW, B=ENC2_B_RAW, C=GND, S1=ENC2_SW, S2=GND | ALPS EC11E: A·C·B 한쪽, 스위치 두 핀 반대쪽. 무한 회전으로 쓴다 |
| R104 | 10k | 1=3V3_AUX, 2=ENC2_A_RAW | ALPS 권장 필터 풀업 |
| R105 | 10k | 1=ENC2_A_RAW, 2=ENC2_A | ALPS 권장 필터 직렬 |
| C102 | 10n | 1=ENC2_A, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| R106 | 10k | 1=3V3_AUX, 2=ENC2_B_RAW | ALPS 권장 필터 풀업 |
| R107 | 10k | 1=ENC2_B_RAW, 2=ENC2_B | ALPS 권장 필터 직렬 |
| C103 | 10n | 1=ENC2_B, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| SW22 | EC11E 누름 ENC3 | A=ENC3_A_RAW, B=ENC3_B_RAW, C=GND, S1=ENC3_SW, S2=GND | ALPS EC11E: A·C·B 한쪽, 스위치 두 핀 반대쪽. 무한 회전으로 쓴다 |
| R108 | 10k | 1=3V3_AUX, 2=ENC3_A_RAW | ALPS 권장 필터 풀업 |
| R109 | 10k | 1=ENC3_A_RAW, 2=ENC3_A | ALPS 권장 필터 직렬 |
| C104 | 10n | 1=ENC3_A, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| R110 | 10k | 1=3V3_AUX, 2=ENC3_B_RAW | ALPS 권장 필터 풀업 |
| R111 | 10k | 1=ENC3_B_RAW, 2=ENC3_B | ALPS 권장 필터 직렬 |
| C105 | 10n | 1=ENC3_B, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| SW23 | EC11E 누름 ENC4 | A=ENC4_A_RAW, B=ENC4_B_RAW, C=GND, S1=ENC4_SW, S2=GND | ALPS EC11E: A·C·B 한쪽, 스위치 두 핀 반대쪽. 무한 회전으로 쓴다 |
| R112 | 10k | 1=3V3_AUX, 2=ENC4_A_RAW | ALPS 권장 필터 풀업 |
| R113 | 10k | 1=ENC4_A_RAW, 2=ENC4_A | ALPS 권장 필터 직렬 |
| C106 | 10n | 1=ENC4_A, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| R114 | 10k | 1=3V3_AUX, 2=ENC4_B_RAW | ALPS 권장 필터 풀업 |
| R115 | 10k | 1=ENC4_B_RAW, 2=ENC4_B | ALPS 권장 필터 직렬 |
| C107 | 10n | 1=ENC4_B, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| SW24 | EC11E 누름 ENC5 | A=ENC5_A_RAW, B=ENC5_B_RAW, C=GND, S1=ENC5_SW, S2=GND | ALPS EC11E: A·C·B 한쪽, 스위치 두 핀 반대쪽. 무한 회전으로 쓴다 |
| R116 | 10k | 1=3V3_AUX, 2=ENC5_A_RAW | ALPS 권장 필터 풀업 |
| R117 | 10k | 1=ENC5_A_RAW, 2=ENC5_A | ALPS 권장 필터 직렬 |
| C108 | 10n | 1=ENC5_A, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| R118 | 10k | 1=3V3_AUX, 2=ENC5_B_RAW | ALPS 권장 필터 풀업 |
| R119 | 10k | 1=ENC5_B_RAW, 2=ENC5_B | ALPS 권장 필터 직렬 |
| C109 | 10n | 1=ENC5_B, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| SW25 | EC11E 누름 ENC6 | A=ENC6_A_RAW, B=ENC6_B_RAW, C=GND, S1=ENC6_SW, S2=GND | ALPS EC11E: A·C·B 한쪽, 스위치 두 핀 반대쪽. 무한 회전으로 쓴다 |
| R120 | 10k | 1=3V3_AUX, 2=ENC6_A_RAW | ALPS 권장 필터 풀업 |
| R121 | 10k | 1=ENC6_A_RAW, 2=ENC6_A | ALPS 권장 필터 직렬 |
| C110 | 10n | 1=ENC6_A, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| R122 | 10k | 1=3V3_AUX, 2=ENC6_B_RAW | ALPS 권장 필터 풀업 |
| R123 | 10k | 1=ENC6_B_RAW, 2=ENC6_B | ALPS 권장 필터 직렬 |
| C111 | 10n | 1=ENC6_B, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| SW26 | EC11E 누름 NAV | A=NAV_A_RAW, B=NAV_B_RAW, C=GND, S1=NAV_SW, S2=GND | ALPS EC11E: A·C·B 한쪽, 스위치 두 핀 반대쪽. 무한 회전으로 쓴다 |
| R124 | 10k | 1=3V3_AUX, 2=NAV_A_RAW | ALPS 권장 필터 풀업 |
| R125 | 10k | 1=NAV_A_RAW, 2=NAV_A | ALPS 권장 필터 직렬 |
| C112 | 10n | 1=NAV_A, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| R126 | 10k | 1=3V3_AUX, 2=NAV_B_RAW | ALPS 권장 필터 풀업 |
| R127 | 10k | 1=NAV_B_RAW, 2=NAV_B | ALPS 권장 필터 직렬 |
| C113 | 10n | 1=NAV_B, 2=GND | ALPS 권장 필터 0.01µF. 10k와 16kHz |
| SW10 | 풋스위치 1 모멘터리 | 1=SEED_D22_FS1, 2=GND |  |
| R90 | 10k | 1=3V3_AUX, 2=SEED_D22_FS1 | 풀업 |
| C90 | 100n | 1=SEED_D22_FS1, 2=GND | 디바운스 보조 |
| R93 | 470R | 1=SEED_D25_LED1, 2=FSLED1_A | 약 2.8mA |
| D20 | 3mm 풋스위치 1 | 1=GND, 2=FSLED1_A |  |
| SW11 | 풋스위치 2 모멘터리 | 1=SEED_D23_FS2, 2=GND |  |
| R91 | 10k | 1=3V3_AUX, 2=SEED_D23_FS2 | 풀업 |
| C91 | 100n | 1=SEED_D23_FS2, 2=GND | 디바운스 보조 |
| R94 | 470R | 1=SEED_D26_LED2, 2=FSLED2_A | 약 2.8mA |
| D21 | 3mm 풋스위치 2 | 1=GND, 2=FSLED2_A |  |
| SW12 | 풋스위치 3 모멘터리 | 1=SEED_D24_FS3, 2=GND |  |
| R92 | 10k | 1=3V3_AUX, 2=SEED_D24_FS3 | 풀업 |
| C92 | 100n | 1=SEED_D24_FS3, 2=GND | 디바운스 보조 |
| R95 | 470R | 1=SEED_D27_LED3, 2=FSLED3_A | 약 2.8mA |
| D22 | 3mm 풋스위치 3 | 1=GND, 2=FSLED3_A |  |

## 넷별 핀

| 넷 | 핀 |
|---|---|
| 3V3_AUX | R42.1, J13.4, R54.1, R55.1, R56.1, R57.1, R58.1, C51.1, C52.1, J20.3, J21.3, FB2.2, C35.1, PF7.1, J22.2, C60.1, C61.1, U20.9, R98.1, C93.1, U21.15, U21.9, R99.1, C94.1, R96.1, R97.1, R100.1, R102.1, R104.1, R106.1, R108.1, R110.1, R112.1, R114.1, R116.1, R118.1, R120.1, R122.1, R124.1, R126.1, R90.1, R91.1, R92.1 |
| 3V3_BUCK | L10.2, C33.1, C34.1, R81.1, FB2.1 |
| BB_BOOT1 | U5.20, C26.1 |
| BB_BOOT2 | U5.19, C27.1 |
| BB_COMP | U5.15, R44.1, C29.1 |
| BB_EN | R37.2, R38.1, R47.1, C114.1, U5.1 |
| BB_EN_PULL | R47.2, D16.2 |
| BB_FB | U5.14, R35.2, R36.1 |
| BB_FSW | U5.6, R39.1 |
| BB_RC | R44.2, C28.1 |
| BB_SW1 | U5.8, C26.2, L1.1 |
| BB_SW2 | U5.10, C27.2, L1.2 |
| BB_VCC | U5.2, U5.21, U5.18, C25.1 |
| BUCK_BST | U10.6, C32.1 |
| BUCK_EN | U10.5, R80.2 |
| BUCK_FB | U10.4, R81.2, R82.1 |
| BUCK_SW | U10.2, C32.2, L10.1 |
| BUCK_VIN | FB3.2, U10.3, C30.1, C31.1, R80.1, PF8.1 |
| BUF_OUT | U1.2, U1.1, R4.1 |
| BYPASS | K1.12, K1.22 |
| DISPLAY_BLK | J22.8, R60.2, R61.1 |
| EFUSE_DVDT | U4.12, C13.1 |
| EFUSE_FLT | U4.14, D16.1 |
| EFUSE_ILIM | U4.11, R34.1 |
| EFUSE_OV | U4.5, R14.2, R15.1 |
| EFUSE_RTN | U4.6, U4.17, U4.8, R15.2, R34.2, C13.2 |
| EFUSE_UV | U4.3, R13.2, R14.1 |
| ENC1_A | U20.21, R101.2, C100.1 |
| ENC1_A_RAW | SW20.A, R100.2, R101.1 |
| ENC1_B | U20.22, R103.2, C101.1 |
| ENC1_B_RAW | SW20.B, R102.2, R103.1 |
| ENC1_SW | U20.23, SW20.S1 |
| ENC2_A | U20.24, R105.2, C102.1 |
| ENC2_A_RAW | SW21.A, R104.2, R105.1 |
| ENC2_B | U20.25, R107.2, C103.1 |
| ENC2_B_RAW | SW21.B, R106.2, R107.1 |
| ENC2_SW | U20.26, SW21.S1 |
| ENC3_A | U20.1, R109.2, C104.1 |
| ENC3_A_RAW | SW22.A, R108.2, R109.1 |
| ENC3_B | U20.2, R111.2, C105.1 |
| ENC3_B_RAW | SW22.B, R110.2, R111.1 |
| ENC3_SW | U20.3, SW22.S1 |
| ENC4_A | U20.4, R113.2, C106.1 |
| ENC4_A_RAW | SW23.A, R112.2, R113.1 |
| ENC4_B | U20.5, R115.2, C107.1 |
| ENC4_B_RAW | SW23.B, R114.2, R115.1 |
| ENC4_SW | U20.6, SW23.S1 |
| ENC5_A | U21.21, R117.2, C108.1 |
| ENC5_A_RAW | SW24.A, R116.2, R117.1 |
| ENC5_B | U21.22, R119.2, C109.1 |
| ENC5_B_RAW | SW24.B, R118.2, R119.1 |
| ENC5_SW | U21.23, SW24.S1 |
| ENC6_A | U21.24, R121.2, C110.1 |
| ENC6_A_RAW | SW25.A, R120.2, R121.1 |
| ENC6_B | U21.25, R123.2, C111.1 |
| ENC6_B_RAW | SW25.B, R122.2, R123.1 |
| ENC6_SW | U21.26, SW25.S1 |
| EXP_RING | J12.R, R50.2, R59.1 |
| EXP_TIP | J12.T, R51.2, R52.1 |
| FB | U1.6, R7.2, R8.1 |
| FSLED1_A | R93.2, D20.2 |
| FSLED2_A | R94.2, D21.2 |
| FSLED3_A | R95.2, D22.2 |
| GND | J3.1, D15.2, C46.2, U4.9, C7.2, C37.2, C38.2, C39.2, C41.2, R38.2, C114.2, U5.5, U5.9, U5.17, R39.2, C25.2, C42.2, C43.2, C44.2, C45.2, R36.2, C28.2, C29.2, C10.2, C17.2, U2.3, C16.2, C9.1, R48.2, C6.1, C47.2, C11.2, C12.2, R20.2, C14.2, J1.S, R1.2, C24.2, R3.2, R5.2, C23.2, R6.2, R8.2, R10.2, Q4.1, R18.2, U6.4, U6.2, R46.2, C49.2, C48.2, J4.20, J4.40, U11.5, C40.2, J11.S, J12.S, C50.2, C53.2, J13.6, J13.9, C51.2, C52.2, J2.S, R71.2, U3.5, R73.2, R74.2, J20.2, J20.4, PF2.1, J21.2, J21.4, C36.2, U10.1, C30.2, C31.2, C33.2, C34.2, R82.2, C35.2, J22.1, R61.2, C60.2, C61.2, U20.17, U20.16, U20.15, U20.10, C93.2, U21.17, U21.16, U21.10, C94.2, SW20.C, SW20.S2, C100.2, C101.2, SW21.C, SW21.S2, C102.2, C103.2, SW22.C, SW22.S2, C104.2, C105.2, SW23.C, SW23.S2, C106.2, C107.2, SW24.C, SW24.S2, C108.2, C109.2, SW25.C, SW25.S2, C110.2, C111.2, SW26.C, SW26.S2, C112.2, C113.2, SW10.2, C90.2, D20.1, SW11.2, C91.2, D21.1, SW12.2, C92.2, D22.1 |
| IN_A | R1.1, R2.1, K1.14 |
| IN_B | R2.2, C1.1 |
| IN_C | C1.2, C24.1, R3.1, U1.3 |
| IN_TIP | J1.T, K1.11 |
| K1_A1 | K1.A1, R33.2, D4.1 |
| K1_COIL | K1.A2, D17.1, Q4.3 |
| K1_FLY | D4.2, D17.2 |
| MIDI_IN_SINK | J10.T, D30.2, U11.2 |
| MIDI_IN_SRC | J10.R, R40.1 |
| MIDI_OUT_SINK | J11.T, R43.2 |
| MIDI_OUT_SRC | J11.R, R42.2 |
| NAV_A | U21.1, R125.2, C112.1 |
| NAV_A_RAW | SW26.A, R124.2, R125.1 |
| NAV_B | U21.2, R127.2, C113.1 |
| NAV_B_RAW | SW26.B, R126.2, R127.1 |
| NAV_SW | U21.3, SW26.S1 |
| OPTO_A | R40.2, D30.1, U11.1 |
| OUT2_FB | U3.2, R72.2, R73.1 |
| OUT2_IN | C70.2, R71.1, U3.3 |
| OUT2_R | R70.2, C72.1 |
| OUT2_TIP | J2.R, C72.2, R74.1 |
| OUT_C | C5.2, R10.1, K1.24 |
| OUT_IN | C3.2, R6.1, U1.5 |
| OUT_R | R9.2, C5.1 |
| OUT_TIP | K1.21, J2.T |
| PFAIL_SENSE | U6.3, R45.2, R46.1, C49.1 |
| PUMP_N | U2.4, C8.2 |
| PUMP_P | U2.2, C8.1 |
| Q4_B | Q4.2, R17.2, R18.1, U6.1 |
| Q5_B | Q5.2, R48.1 |
| SD_CLK | J13.5, R53.2 |
| SEED_3V3A | J4.21, R50.1, R51.1, D18.1, D19.1, PF4.1 |
| SEED_3V3D | J4.38, U11.6, R41.1, C40.1, PF6.1 |
| SEED_AUDIO_IN1 | R4.2, R5.1, C23.1, J4.16 |
| SEED_AUDIO_OUT1 | C3.1, J4.18 |
| SEED_AUDIO_OUT2 | J4.19, C70.1 |
| SEED_D0_K1_DRIVE | R17.1, J4.1 |
| SEED_D10_SPI1_MOSI | J4.11, J20.6, J21.6, J22.4 |
| SEED_D11_I2C1_SCL | J4.12, J20.11, J21.11, U20.12, U21.12, R96.2 |
| SEED_D12_I2C1_SDA | J4.13, J20.12, J21.12, U20.13, U21.13, R97.2 |
| SEED_D13_USART1_TX | J4.14, R43.1 |
| SEED_D14_USART1_RX | J4.15, U11.4, R41.2 |
| SEED_D15_EXP_ADC | J4.22, R52.2, D18.2, C50.1 |
| SEED_D16_DISPLAY_BL_PWM | J4.23, J20.10, J21.10, R60.1 |
| SEED_D17_DISPLAY_DC | J4.24, J20.8, J21.8, J22.6 |
| SEED_D18_DISPLAY_RST | J4.25, J20.9, J21.9, J22.5 |
| SEED_D19_MCP_INT_A | J4.26, J20.13, J21.13, U20.20 |
| SEED_D1_SDMMC1_D3 | J4.2, J13.2, R58.2 |
| SEED_D20_VMON_ADC | R21.2, J4.27 |
| SEED_D21_MCP_INT_B | J4.28, J20.14, J21.14, U21.20 |
| SEED_D22_FS1 | J4.29, J20.15, J21.15, SW10.1, R90.2, C90.1 |
| SEED_D23_FS2 | J4.30, J20.16, J21.16, SW11.1, R91.2, C91.1 |
| SEED_D24_FS3 | J4.31, J20.17, J21.17, SW12.1, R92.2, C92.1 |
| SEED_D25_LED1 | J4.32, J20.18, J21.18, R93.1 |
| SEED_D26_LED2 | J4.33, J20.19, J21.19, R94.1 |
| SEED_D27_LED3 | J4.34, J20.20, J21.20, R95.1 |
| SEED_D28_EXP_RING_ADC | J4.35, R59.2, D19.2, C53.1 |
| SEED_D2_SDMMC1_D2 | J4.3, J13.1, R57.2 |
| SEED_D3_SDMMC1_D1 | J4.4, J13.8, R56.2 |
| SEED_D4_SDMMC1_D0 | J4.5, J13.7, R55.2 |
| SEED_D5_SDMMC1_CMD | J4.6, J13.3, R54.2 |
| SEED_D6_SDMMC1_CK | J4.7, R53.1 |
| SEED_D7_SPI1_NSS | J4.8, J20.7, J21.7, J22.7 |
| SEED_D8_SPI1_SCK | J4.9, J20.5, J21.5, J22.3 |
| SEED_VIN | R32.2, C11.1, C12.1, J4.39 |
| U1B_OUT | U1.7, R7.1, R9.1 |
| U20_RESET | U20.18, R98.2 |
| U21_RESET | U21.18, R99.2 |
| U3A_OUT | U3.1, R72.1, R70.1 |
| U3B_OUT | U3.6, U3.7 |
| VIN_JACK | J3.2, FB1.1 |
| VIN_PROT | U4.15, U4.16, C7.1, C37.1, C38.1, C39.1, C41.1, R37.1, U5.7, R19.1, R45.1 |
| VIN_RAW | FB1.2, D15.1, C46.1, U4.1, U4.2, R13.1, PF1.1 |
| VMON | R19.2, R20.1, C14.1, R21.1 |
| VNEG | R11.2, C6.2, C47.1, U1.4, U3.4, PF5.1 |
| VNEG_Q | Q5.3, R11.1 |
| VNEG_RAW | U2.5, C9.2, Q5.1 |
| VPOS | R16.2, C10.1, C17.1, U1.8, U3.8, PF3.1 |
| VSYS | U5.11, U5.12, U5.13, C42.1, C43.1, C44.1, C45.1, R35.1, R16.1, U2.8, C16.1, R32.1, R33.1, U6.5, C48.1, J20.1, J21.1, FB3.1, C36.1 |
