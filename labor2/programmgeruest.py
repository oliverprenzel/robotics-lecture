# Labor 2 - Programmgeruest Positionsbestimmung und Navigation
#
# Am CyberPi laeuft MicroPython 1.12. Was am PC funktioniert, scheitert dort zum Teil:
#   - nur ASCII: keine Umlaute, kein Grad-Zeichen, auch nicht in Kommentaren
#   - keine f-Strings: statt f"x={x:.2f}" schreiben "x={:.2f}".format(x)
#   - kein math.hypot: math.sqrt(dx * dx + dy * dy)
#   - time.time() liefert nur ganze Sekunden: fuer Zeiten time.ticks_ms() (Millisekunden)
# Der Simulator (mbot_sim_start.py) warnt beim Start, wenn eines davon im Programm steht.
#
# Bedienung: Taste B startet und setzt fort, Taste A stoppt jederzeit.
import cyberpi
import mbot2
import math
import time

# Fahrzeugparameter: kalibrierte Werte aus Labor 1 eintragen
R = 0.0          # Radradius in m
B = 0.0          # Spurweite in m

VARIANTE = "B"   # "A": Kurswinkel aus Encodern, "B": Kurswinkel aus Gyroskop
DT = 0.05        # Schleifenzeit in s

# ---- Hardware-Funktionen (wie in Labor 1: EM1 links, EM2 rechts, Motoren gespiegelt) ----
def encoder_winkel():
    # Drehwinkel des linken und rechten Rades in Grad, Vorwaertsfahrt positiv.
    phi_l = mbot2.EM_get_angle(1)
    phi_r = -mbot2.EM_get_angle(2)
    return phi_l, phi_r

def gyro_kurs():
    # Kurswinkel um die Hochachse in Grad, gegen den Uhrzeigersinn positiv.
    # ZU PRUEFEN: Einheit und Vorzeichen (Aufgabe 5.1).
    return cyberpi.get_rotation("z")

def setze_raeder(v_l, v_r):
    # Drehzahl des linken und rechten Rades in U/min, Vorwaertsfahrt positiv.
    pruefe_stopp()
    mbot2.EM_set_speed(v_l, 1)
    mbot2.EM_set_speed(-v_r, 2)

# ---- Tasten (vorgegeben): B startet und setzt fort, A stoppt ----
def pruefe_stopp():
    # Taste A: Motoren aus, das Programm bleibt stehen (neu starten am CyberPi).
    # setze_raeder() und schritt() rufen pruefe_stopp() auf: Jede Fahrschleife
    # laesst sich so mit Taste A abbrechen, auch wenn sie nie von selbst endet.
    if cyberpi.controller.is_press("a"):
        mbot2.EM_set_speed(0, 1)
        mbot2.EM_set_speed(0, 2)
        cyberpi.display.clear()          # sonst liegt der Text ueber der letzten Anzeige
        cyberpi.console.clear()
        zeige_pose("Stopp (Taste A)")
        while True:
            time.sleep(0.1)

def warte_auf_taste():
    # Wartet auf Taste B, zum Beispiel zum Ablesen und Messen zwischen zwei Fahrten.
    cyberpi.console.println("Taste B: weiter")
    while not cyberpi.controller.is_press("b"):
        pruefe_stopp()
        time.sleep(0.02)
    time.sleep(0.5)                      # Zeit, die Hand vom Roboter zu nehmen

# ---- Hilfsfunktionen ----
def normiere(winkel):
    # Winkel in rad auf den Bereich -pi bis +pi abbilden
    return (winkel + math.pi) % (2 * math.pi) - math.pi

def begrenze(wert, grenze):
    # Wert auf den Bereich -grenze bis +grenze beschraenken
    return max(-grenze, min(grenze, wert))

def zeige_pose(text="", ganz=False):
    # Pose auf dem Display des CyberPi zeigen (am PC auch in der Konsole):
    # x, y in m; th = theta in Grad (Variante A: aus den Encodern), g = gyro_kurs() in Grad.
    # Winkel normiert auf -180 bis +180 Grad; ganz=True zeigt sie ungekuerzt (z. B. 368 statt 8).
    th, g = theta, math.radians(gyro_kurs())
    if not ganz:
        th, g = normiere(th), normiere(g)
    print("{} x={:.3f} m  y={:.3f} m  th={:.1f} Grad  g={:.1f} Grad".format(
        text, x, y, math.degrees(th), math.degrees(g)))
    cyberpi.console.println(text)
    cyberpi.console.println("x={:.2f} y={:.2f}".format(x, y))
    cyberpi.console.println("th={:.1f} g={:.1f}".format(math.degrees(th), math.degrees(g)))

# ---- Start: Roboter hinstellen, dann Taste B ----
cyberpi.display.show_label("Labor 2\nTaste B: Start", 16, 0, 0)
while not cyberpi.controller.is_press("b"):
    time.sleep(0.02)
time.sleep(0.5)                          # Hand vom Roboter nehmen
cyberpi.display.clear()
cyberpi.console.clear()

# ---- Positionsbestimmung (vorgegeben) ----
# Pose in m und rad. Am PC zeichnet die Simulation sie mit --pose gestrichelt ins Fenster;
# x, y, theta sind dafuer die Standardnamen. Andere Namen dort angeben, z. B. --pose px,py,kurs
# In Funktionen x, y und theta nur lesen; zuweisen (z. B. x = 0.0) nur ausserhalb von Funktionen.
x, y, theta = 0.0, 0.0, 0.0
cyberpi.reset_rotation("all")
phi_l_alt, phi_r_alt = encoder_winkel()

def schritt():
    global x, y, theta, phi_l_alt, phi_r_alt
    pruefe_stopp()
    phi_l, phi_r = encoder_winkel()
    s_l = R * math.radians(phi_l - phi_l_alt)
    s_r = R * math.radians(phi_r - phi_r_alt)
    phi_l_alt, phi_r_alt = phi_l, phi_r

    ds = (s_l + s_r) / 2
    if VARIANTE == "A":
        theta_neu = theta + (s_r - s_l) / B
    else:
        theta_neu = math.radians(gyro_kurs())

    theta_mittel = theta + normiere(theta_neu - theta) / 2
    x += ds * math.cos(theta_mittel)
    y += ds * math.sin(theta_mittel)
    theta = theta_neu

# ---- Anhalten (vorgegeben): am Ende jeder Fahrfunktion aufrufen, nach der Schleife ----
def anhalten():
    # Motoren stoppen und die Pose fortschreiben, bis beide Raeder stehen: drei Schleifen
    # hintereinander keine Aenderung der Encoderwinkel, hoechstens 20 Schleifen (etwa 1 s)
    setze_raeder(0, 0)
    ruhig = 0
    for _ in range(20):
        alt = encoder_winkel()
        time.sleep(DT)
        schritt()
        ruhig = ruhig + 1 if encoder_winkel() == alt else 0
        if ruhig == 3:
            break

# ---- Fahrfunktionen: von Ihnen zu ergaenzen ----
# Jede Fahrfunktion hat eine Schleife; darin in jedem Durchlauf schritt(), setze_raeder(...)
# und time.sleep(DT). Nach der Schleife (nicht eingerueckt in ihr) anhalten().
def drehe_auf(theta_soll):
    # Teil 5: auf der Stelle drehen, bis |normiere(theta_soll - theta)| < Toleranz
    pass

def fahre_gerade(strecke, theta_soll):
    # Teil 6: Strecke fahren und den Kurswinkel mit einem P-Regler halten
    pass

def fahre_zu(x_ziel, y_ziel):
    # Teil 7: Zielpunkt mit Zieltoleranz anfahren
    pass

# ---- Testbetrieb: Roboter von Hand bewegen und Pose beobachten ----
# Fuer eigene Versuche diese Schleife ersetzen, zum Beispiel:
#     fahre_gerade(0.3, 0.0)
#     zeige_pose("Ende:")
#     warte_auf_taste()          # Werte ablesen; mit Taste B endet das Programm
while True:
    schritt()
    # Pose und Radwinkel (L, R: Encoderwinkel links und rechts in Grad, Aufgabe 5.1)
    print("{:.3f};{:.3f};{:.1f};{};{}".format(x, y, math.degrees(theta), phi_l_alt, phi_r_alt))
    # print sieht man nur am PC; im Hochlade-Modus die Werte auf dem Display ablesen
    cyberpi.display.show_label("x={:.2f} y={:.2f}\nth={:.1f}\nL={} R={}".format(
        x, y, math.degrees(theta), phi_l_alt, phi_r_alt), 16, 0, 0)
    time.sleep(DT)
