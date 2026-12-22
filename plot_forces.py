import numpy as np
import matplotlib.pyplot as plt

h_values = ['0.05', '0.10', '0.15']
Fz_mean = []
rhoInf_old = 1000.0   # было в system/functions
rhoInf_new = 1.225    # воздух
factor = rhoInf_new / rhoInf_old

for h in h_values:
    Fz = []
    with open(f'results_h/forces_h_{h}.dat', 'r') as f:
        lines = f.readlines()
    
    for line in lines[3:]:
        parts = line.split()
        if len(parts) > 3:
            fz_str = parts[3].replace(')', '').replace('(', '')
            try:
                Fz.append(float(fz_str))
            except ValueError:
                continue
    
    if not Fz:
        print(f"Warning: No Fz data for h = {h}")
        continue
    
    start_idx = int(0.8 * len(Fz))
    Fz_steady_old = np.mean(Fz[start_idx:])
    Fz_steady_new = Fz_steady_old * factor   # пересчёт на воздух
    Fz_mean.append(Fz_steady_new)
    print(f'h = {h}: Fz_old = {Fz_steady_old:.4f} N -> Fz_new = {Fz_steady_new:.6f} N (из {len(Fz)} точек)')

if Fz_mean:
    plt.plot([float(h) for h in h_values[:len(Fz_mean)]], Fz_mean, 'o-')
    plt.xlabel('h/c')
    plt.ylabel('Fz, N (rhoInf = 1.225)')
    plt.title('Экранный эффект: Fz(h/c), воздух')
    plt.grid()
    plt.savefig('Fz_vs_h_air.png')
    plt.show()
    print("График сохранён: Fz_vs_h_air.png")
else:
    print("Нет данных для построения графика. Проверьте файлы results_h/")