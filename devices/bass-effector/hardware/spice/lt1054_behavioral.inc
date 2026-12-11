* LT1054 동작 모델, 기본 인버터 구성. 25kHz 위상 1에 CAP+를 VIN, CAP-를 GND에, 위상 2에 CAP+를 GND, CAP-를 VOUT에 붙여
* VOUT에 -VIN을 만든다. ron은 한 위상의 스위치 2개 합. 9옴이면 10mA 손실 0.36V(데이터시트 통상 0.35V), 13.5옴이면 0.54V(최대 0.55V)
.param ron_value=13.5
.subckt lt1054_inverter vin capp capm vout gnd params: ron={ron_value}
Vosc osc gnd PULSE(0 1 0 100n 100n 20u 40u)
Boscn oscn gnd V = 1 - V(osc)
S1 vin capp osc gnd SWI
S2 capm gnd osc gnd SWI
S3 capp gnd oscn gnd SWI
S4 capm vout oscn gnd SWI
.model SWI SW (RON={ron / 2} ROFF=1e9 VT=0.5 VH=0.1)
.ends
