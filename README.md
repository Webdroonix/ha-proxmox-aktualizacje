<img src="images/icon.png" width="96" align="right" alt="ikona">

# 🖥️ Proxmox – aktualizacje (Home Assistant)

[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz) [![Release](https://img.shields.io/github/v/release/Webdroonix/ha-proxmox-aktualizacje)](https://github.com/Webdroonix/ha-proxmox-aktualizacje/releases) [![Validate](https://github.com/Webdroonix/ha-proxmox-aktualizacje/actions/workflows/validate.yml/badge.svg)](https://github.com/Webdroonix/ha-proxmox-aktualizacje/actions/workflows/validate.yml) ![License](https://img.shields.io/github/license/Webdroonix/ha-proxmox-aktualizacje)

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Webdroonix&repository=ha-proxmox-aktualizacje&category=integration)

Sprawdzanie i **instalowanie aktualizacji Proxmox VE z poziomu Home Assistant** – z paskiem postępu, listą pakietów,
informacją o potrzebnym restarcie i przyciskiem restartu. Wbudowana integracja Proxmox VE tylko *pokazuje*, że są aktualizacje – ta je instaluje.

*Install Proxmox VE updates from Home Assistant (progress, package list, reboot-needed sensor).* (English below)

## Bezpieczeństwo
- HA łączy się przez SSH **kluczem, który może uruchomić tylko jeden skrypt** (`/usr/local/bin/ha-pve`) – wpis w `authorized_keys` ma `command="…",restrict`: bez konsoli, bez przekierowań portów.
- Skrypt zna 4 polecenia: `check`, `upgrade` (`apt-get dist-upgrade`, nieinteraktywnie, zachowuje Twoje pliki konfiguracyjne), `status`, `reboot`.
- **Restart nigdy nie jest automatyczny** (jeśli HA działa jako VM na tym Proxmoxie, restart go wyłączy) – tylko przyciskiem.
- Żadnych haseł – klucz generuje integracja.

## Co daje
| Encja | Opis |
|---|---|
| `update.proxmox_…_aktualizacja_systemu` | wersja pve-manager, lista pakietów (informacje o wydaniu), **Zainstaluj**, postęp w % |
| `sensor.proxmox_…_oczekujace_aktualizacje` | liczba pakietów (w atrybutach: ile od Proxmoxa, lista) |
| `sensor.proxmox_…_jadro` | uruchomione jądro + najnowsze zainstalowane |
| `binary_sensor.proxmox_…_wymaga_restartu` | `on`, gdy zainstalowano nowe jądro |
| `button.…_sprawdz_aktualizacje`, `button.…_uruchom_ponownie_proxmox` | sprawdź teraz / restart (z potwierdzeniem w UI) |
| zdarzenie `proxmox_aktualizacje_zakonczone` | koniec instalacji (`ok`, `wiadomosc`) – do powiadomień |

Sprawdzanie co 6 h (`apt-get update`), w trakcie instalacji postęp co 10 s.

## Instalacja
1. HACS → ⋮ → *Własne repozytoria* → `https://github.com/Webdroonix/ha-proxmox-aktualizacje`, kategoria **Integracja** → Pobierz → restart HA.
2. Ustawienia → Urządzenia i usługi → **Dodaj integrację** → „Proxmox – aktualizacje” → adres Proxmoxa.
3. Integracja pokaże **jedno polecenie** – wklej je w Proxmox → serwer → **Shell**. Gdy wypisze `GOTOWE`, kliknij **Zatwierdź**.

## Przykład: powiadomienie po instalacji
```yaml
automation:
  - triggers:
      - trigger: event
        event_type: proxmox_aktualizacje_zakonczone
    actions:
      - action: notify.mobile_app_moj_telefon
        data:
          title: Proxmox
          message: "{{ trigger.event.data.wiadomosc }}"
```

## Kto dostaje powiadomienie (od 1.1.0)

**Ustawienia → Urządzenia i usługi → Proxmox – aktualizacje → Konfiguruj:**

- **Wyślij na telefony** – wybierz telefony (aplikacja Home Assistant), które mają dostać wiadomość, że aktualizacja się skończyła,
- **Powiadomienie w HA** – dzwonek w Home Assistant. **Widzą je wszyscy użytkownicy HA** (np. domownicy) – wyłącz, jeśli serwer obchodzi tylko Ciebie.

Domyślnie działa jak wcześniej (dzwonek włączony, bez telefonów). Zdarzenie `proxmox_aktualizacje_zakonczone` jest wysyłane zawsze.

## Odinstalowanie
Na Proxmoxie usuń linię z `home-assistant` w `/root/.ssh/authorized_keys` oraz plik `/usr/local/bin/ha-pve`.

---
## English
Custom integration that checks and installs Proxmox VE updates from Home Assistant. It connects over SSH with a key
restricted (`command=…,restrict`) to a small helper (`check | upgrade | status | reboot`). Provides an update entity with
install + progress + release notes, pending-packages and kernel sensors, a reboot-required binary sensor and buttons.
Reboots are never automatic. Setup: add the integration, paste the one-line command it shows into the Proxmox node shell.

Since 1.1.0 (Configure): send the "update finished" message only to chosen phones and/or turn off the HA notification, which every HA user can see.

## Licencja / License
MIT · Nieoficjalna integracja, niezwiązana z Proxmox Server Solutions GmbH.
