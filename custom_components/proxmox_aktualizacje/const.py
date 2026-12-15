DOMAIN = "proxmox_aktualizacje"
CONF_HOST = "host"
CONF_PORT = "port"
CONF_USER = "user"
CONF_KEY = "private_key"
CHECK_HOURS = 6
# Options: where the "update finished" message goes
CONF_NOTIFY_HA = "powiadomienie_w_ha"   # HA bell – every HA user sees it (default on, like before)
CONF_PHONES = "telefony"                 # notify.mobile_app_* services, only these phones get it
