import numpy as np
import matplotlib.pyplot as plt

def read_fz(filename):
    Fz = []
    with open(filename, 'r') as f:
        lines = f.readlines()
    for line in lines[3:]:
        parts = line.split()
        if len(parts) > 3:
            fz_str = parts[3].replace(')', '').replace('(', '')
            try:
                Fz.append(float(fz_str))
            except ValueError:
                continue
    return np.array(Fz)

# Без винта (h = 0.05)
Fz_no_prop = read_fz('results_h/forces_h_0.05.dat')
# С винтом
Fz_with_prop = read_fz('results_h/forces_with_propeller.dat')

# Строим график
plt.figure(figsize=(10, 6))
plt.plot(Fz_no_prop, label='Без винта', alpha=0.7)
plt.plot(Fz_with_prop, label='С винтом (propellerDisk)', alpha=0.7)
plt.xlabel('Итерация')
plt.ylabel('Fz, N')
plt.title('Вклад винта в подъёмную силу (h/c = 0.05)')
plt.legend()
plt.grid()
plt.savefig('Fz_with_vs_without_propeller.png')
plt.show()
print("График сохранён: Fz_with_vs_without_propeller.png")
