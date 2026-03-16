# ph_calculate.py
V3 = float(input("Voltage in PH3 solution: "))
PH3 = 3.0
V7 = float(input("Voltage in PH7 solution: "))
PH7 = 7.0

a = (PH7 - PH3) / (V7 - V3)
b = PH3 - a * V3

print("Calibration values for config/calibration.yaml:")
print(f"ph:\n  a: {a}\n  b: {b}")
