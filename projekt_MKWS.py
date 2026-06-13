import matplotlib.cm as cm
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np


def oblicz_granice_palnosci(T, P):
    """Calculates physically consistent LFL and UFL for methane up to 1000 K.

    Uses an asymptotic saturation model for high temperatures and pressures to
    prevent unphysical UFL explosion.
    """
    T0 = 298.0
    LFL_0 = 5.0
    UFL_0 = 15.0

    # 1. Dolna granica (LFL) - maleje liniowo, ale stabilizuje się nad zerem
    if T > T0:
        LFL_T = LFL_0 * (1.0 - 0.00072 * (T - T0))
    else:
        LFL_T = LFL_0 * (1.0 - 0.00072 * (T - T0))
    LFL_T = max(0.6, LFL_T)

    # 2. Górna granica (UFL) - model asymptotyczny (saturacja)
    # Zapobiega ucieczce linii w kosmos przy 1000 K
    dT = T - T0

    # Zamiast czystego mnożenia liniowego, stosujemy funkcję wygładzającą wzrost
    # Maksymalny teoretyczny wzrost UFL z powodu samej temperatury ograniczamy do ok. 2.5x
    wspolczynnik_T = 1.0 + 1.8 * np.tanh(0.0015 * dT)
    UFL_base = UFL_0 * wspolczynnik_T

    # Wpływ ciśnienia (Zabetakis) również wygładzony przy ekstremach
    if P >= 0.1:
        wplyw_P = 20.6 * np.log10(P / 0.1)
    else:
        wplyw_P = UFL_base * (P / 0.1 - 1.0)

    UFL_TP = UFL_base + wplyw_P

    # Fizyczny sufit - mieszanina powyżej 85% metanu nie ma dość tlenu (w powietrzu),
    # by podtrzymać jakikolwiek front płomienia, nawet przy 1000 K.
    UFL_TP = min(85.0, max(UFL_TP, LFL_T + 2.0))

    return LFL_T, UFL_TP


def oblicz_energie_spalania(stezenie, czy_palna):
    """Calculates the energy density in kJ per liter of mixture."""
    if not czy_palna:
        return 0.0

    C_st = 9.51
    E_max = (890.0 / 22.4) * (C_st / 100.0)

    if stezenie <= C_st:
        energia = (stezenie / C_st) * E_max
    else:
        dostepny_tlen = (100.0 - stezenie) * 0.21
        efektywnosc_tlenowa = dostepny_tlen / (21.0 - C_st * 0.21)
        energia = E_max * efektywnosc_tlenowa

    return max(0.0, energia)


def oblicz_samozaplon(stezenie, P):
    """Calculates the Autoignition Temperature (AIT) in Kelvin."""
    T_ait_0 = 858.0  # K
    P_safe = max(0.1, P)
    wplyw_cisnienia = 65.0 * np.log10(P_safe / 0.1)
    wplyw_stezenia = 15.0 * (stezenie - 9.51) ** 2
    return T_ait_0 - wplyw_cisnienia + wplyw_stezenia


# =============================================================================
# USER INPUT (via console)
# =============================================================================
print("=== METHANE SAFETY CONTROL PANEL ===")
try:
    test_C = float(
        input(
            "Enter methane concentration [% vol.] (range: 0-100%, recommended 5-15%): "
        )
    )
    test_T = float(
        input("Enter initial sample temperature [K] (range: 173-1000 K): ")
    )
    P_przestrzeni = float(
        input("Enter system pressure [MPa] (e.g., 0.1 for 1 bar): ")
    )
    print("\nGenerating charts... Please wait.")
except ValueError:
    print(
        "\n[ERROR] Invalid input value! Please use a dot as a decimal separator."
    )
    exit()

# Generowanie osi
temperatury_granic = np.linspace(173, 1000, 300)
temperatury_energii = np.linspace(173.15, 1000.0, 8)
kolory_energii = cm.plasma(np.linspace(0, 0.85, 8))
cisnienia_ait = [0.1, 0.5, 1.0, 2.0, 5.0]
kolory_ait = cm.viridis(np.linspace(0, 0.9, 5))

# Obliczenia punktu użytkownika
LFL_akt, UFL_akt = oblicz_granice_palnosci(test_T, P_przestrzeni)
czy_palna_test = LFL_akt <= test_C <= UFL_akt
energia_test = oblicz_energie_spalania(test_C, czy_palna_test)

ait_dla_stezenia_probki = oblicz_samozaplon(test_C, P_przestrzeni)
czy_samozaplon = test_T >= ait_dla_stezenia_probki

status_tekst = "EXPLOSION HAZARD" if czy_palna_test else "SAFE MIXTURE"
kolor_statusu = "red" if czy_palna_test else "green"

# Obliczenie wektorów LFL/UFL do wykresu 1
lfl_punkty, ufl_punkty = [], []
for t in temperatury_granic:
    lfl, ufl = oblicz_granice_palnosci(t, P_przestrzeni)
    lfl_punkty.append(lfl)
    ufl_punkty.append(ufl)

lfl_punkty = np.array(lfl_punkty)
ufl_punkty = np.array(ufl_punkty)

# Dynamiczne dopasowanie osi stężeń na podstawie wyliczonego sufitu UFL
max_ufl_w_zakresie = np.max(ufl_punkty)
limit_stezenia = max(25.0, min(100.0, max_ufl_w_zakresie + 5))


# =============================================================================
# WINDOW 1: Flammability Limits vs Temperature
# =============================================================================
plt.figure("Window 1: Methane Flammability Limits", figsize=(9, 6))

plt.fill_between(
    temperatury_granic,
    lfl_punkty,
    ufl_punkty,
    color="orange",
    alpha=0.15,
    label="Flammability Zone",
)
plt.plot(
    temperatury_granic,
    lfl_punkty,
    color="darkred",
    linewidth=2,
    linestyle="--",
    label="LFL (Lower Limit)",
)
plt.plot(
    temperatury_granic,
    ufl_punkty,
    color="crimson",
    linewidth=2,
    linestyle="--",
    label="UFL (Upper Limit)",
)
plt.axhline(
    y=9.51,
    color="darkblue",
    linestyle="-.",
    alpha=0.4,
    label="Stoichiometric (9.51%)",
)

# Linie pionowe rzutujące temperatury z okna nr 2
for t, kol in zip(temperatury_energii, kolory_energii):
    plt.axvline(x=t, color=kol, linestyle=":", alpha=0.4)

plt.scatter(
    test_T,
    test_C,
    color=kolor_statusu,
    s=150,
    marker="o",
    edgecolors="black",
    zorder=10,
    label=f"Your Sample ({test_T} K, {test_C}%)",
)

plt.title(
    f"Temperature Effect on Flammability Limits (P = {P_przestrzeni} MPa)\nSample Status: {status_tekst.upper()}",
    fontweight="bold",
    color=kolor_statusu,
)
plt.xlabel("Temperature [K]")
plt.ylabel("Methane Concentration [% vol.]")
plt.xlim(170, 1005)
plt.ylim(0, limit_stezenia)
plt.grid(True, linestyle=":", alpha=0.6)
plt.legend(loc="upper left", fontsize=9)


# =============================================================================
# WINDOW 2: Released Energy Profiles
# =============================================================================
plt.figure("Window 2: Explosion Energetics", figsize=(9, 6))

stezenia_profil = np.linspace(0, limit_stezenia, 500)

for T_akt, kol in zip(temperatury_energii, kolory_energii):
    LFL_temp, UFL_temp = oblicz_granice_palnosci(T_akt, P_przestrzeni)

    energia_profil = []
    for c in stezenia_profil:
        palna = LFL_temp <= c <= UFL_temp
        energia_profil.append(oblicz_energie_spalania(c, palna))

    plt.plot(
        stezenia_profil,
        energia_profil,
        color=kol,
        linewidth=1.8,
        label=f"T = {T_akt:.1f} K",
    )

plt.axvline(x=9.51, color="darkblue", linestyle="-.", alpha=0.5)

plt.scatter(
    test_C,
    energia_test,
    color=kolor_statusu,
    s=180,
    marker="o",
    edgecolors="black",
    zorder=10,
    label=f"Sample Energy: {energia_test:.2f} kJ/L",
)

plt.title(
    f"Released Energy Profile for 8 Temperatures (P = {P_przestrzeni} MPa)\nSample Status: {status_tekst.upper()}",
    fontweight="bold",
    color=kolor_statusu,
)
plt.xlabel("Methane Concentration [% vol.]")
plt.ylabel("Released Heat Energy [kJ / liter]")
plt.xlim(0, limit_stezenia)
plt.ylim(-0.2, 4.3)
plt.grid(True, linestyle=":", alpha=0.6)
plt.legend(loc="upper right", fontsize=8, ncol=2)


# =============================================================================
# WINDOW 3: Autoignition Chart
# =============================================================================
plt.figure("Window 3: Autoignition Temperature (AIT)", figsize=(9, 6))

stezenia_ait_profil = np.linspace(4, 16, 200)
gorny_limit_y = max(1100, test_T + 100)

ait_probki_profil = np.array(
    [oblicz_samozaplon(c, P_przestrzeni) for c in stezenia_ait_profil]
)

plt.fill_between(
    stezenia_ait_profil,
    ait_probki_profil,
    gorny_limit_y,
    color="crimson",
    alpha=0.15,
    label=f"Autoignition Zone at {P_przestrzeni} MPa",
)

for P_akt, kol in zip(cisnienia_ait, kolory_ait):
    ait_profil = [oblicz_samozaplon(c, P_akt) for c in stezenia_ait_profil]

    jest_probka = np.isclose(P_akt, P_przestrzeni)
    grubosc = 3.5 if jest_probka else 1.5
    styl = "-" if jest_probka else "--"

    plt.plot(
        stezenia_ait_profil,
        ait_profil,
        color=kol,
        linewidth=grubosc,
        linestyle=styl,
        label=f"AIT Limit at P = {P_akt} MPa ({int(P_akt*10)} bar)"
        + (" [Your Pressure]" if jest_probka else ""),
    )

kolor_ait_statusu = "darkred" if czy_samozaplon else "darkgreen"
status_ait_tekst = "AUTOIGNITION!" if czy_samozaplon else "NO AUTOIGNITION"

plt.scatter(
    test_C,
    test_T,
    color=kolor_ait_statusu,
    s=180,
    marker="o",
    edgecolors="black",
    zorder=10,
    label=f"Sample State ({test_C}%, {test_T} K)",
)

plt.axvline(x=9.51, color="darkblue", linestyle="-.", alpha=0.4)

plt.title(
    f"Sample Thermal Conditions vs. AIT Barriers\n"
    f"State: {test_T} K -> {status_ait_tekst} (Threshold: {ait_dla_stezenia_probki:.1f} K)",
    fontweight="bold",
    color="red" if czy_samozaplon else "green",
)

plt.xlabel("Methane Concentration [% vol.]")
plt.ylabel("Actual System Temperature [K]")
plt.xlim(4, 16)
plt.ylim(100, gorny_limit_y)
plt.grid(True, linestyle=":", alpha=0.6)
plt.legend(loc="upper right", fontsize=9)

plt.show()
