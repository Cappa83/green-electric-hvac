# Green Electric HVAC einrichten – Geräte-ID und Local Key

[English](LOCAL-KEY.md) · [Installation](INSTALLATION.md) · [Zurück zur Übersicht](../README.md)

**Für v0.1.4 brauchst du die Geräte-ID, den aktuellen Local Key und die LAN-Adresse
derselben Anlage.** Der Local Key ist der geheime Schlüssel für die lokale
Verbindung. Er unterscheidet sich vom E-Mail-Code, vom WLAN-Passwort und von
einem API-Schlüssel. Die Produkt-ID `hw50w7qvxluhslkk` kennzeichnet das unterstützte
[Green-Electric-Geräteprofil](../custom_components/green_electric/devices/green_electric_hvac.yaml).
Mehrere Anlagen können diese Produkt-ID haben. Jede braucht ihre eigenen Zugangsdaten.

> **Du hast nur die Hersteller-App SmartLife-SmartHome?** In Version 2.1.2 ließ
> sich die Geräte-ID ablesen. Der geprüfte Geräteexport enthielt keinen Local Key.
> Für neue Besitzer ist bisher kein allgemein nutzbarer Weg vom App-Konto allein
> zum Schlüssel nachgewiesen. Lass die Kopplung bestehen und prüfe zuerst die
> folgenden Möglichkeiten.

## Welcher Weg passt zu dir?

| Deine Ausgangslage | Was du tun kannst | Kosten und Grenzen |
| --- | --- | --- |
| Du hast ID und aktuellen Schlüssel. | [Direkt in Home Assistant einrichten](#in-home-assistant-einrichten). | Für die lokale Steuerung braucht die Integration kein Cloud-Abo. |
| Eine eigene Integration steuert die Anlage bereits lokal. | [Vorhandene Zugangsdaten nutzen](#vorhandene-zugangsdaten-nutzen). | Kein neuer Dienst nötig. Eine maskierte Anzeige reicht für einen Wechsel nicht aus. |
| Dein eigenes autorisiertes Tuya-Projekt sieht die Anlage. | [Die Geräte-API abfragen](#gerätedetails-abfragen). | Nur im vorhandenen Berechtigungsumfang. Kontingente, Laufzeiten und mögliche Gebühren vorher prüfen. |
| Du hast nur die Hersteller-App. | [ID feststellen](#geräte-id-in-der-hersteller-app) und [beim Betreiber nachfragen](#offiziellen-zugang-erfragen). | Die Vorschau genügt für die ID. Eine Schlüsselausgabe ist nicht zugesichert. |
| Du erwägst eine andere App oder eine Datenfreigabe. | [Voraussetzungen prüfen](#andere-apps-und-datenfreigaben). | Kein bestätigter Schlüsselweg für dieses Modell. Keine kostenpflichtige Freischaltung auf Verdacht. |

## Geräte-ID in der Hersteller-App

Geprüft mit [SmartLife-SmartHome von ACSmart](https://play.google.com/store/apps/details?id=com.tcl.smarthome)
für Android, Version **2.1.2**, Paket `com.tcl.smarthome`. Die Menünamen unten
entsprechen der englischen App-Oberfläche.

1. Öffne im Profil **Settings → Privacy Policy Management → Export Device Data**.
2. Wähle unter **Select Device** genau eine deiner Anlagen und tippe auf **Next Step**.
3. Lies in **Preview** die **Device ID** ab. Bei mehreren Geräten kannst du die
   **Device MAC Address** mit der Geräteliste deines Routers abgleichen. Ermittle
   dort auch die aktuelle lokale IPv4-Adresse.
4. Verlasse die Vorschau. **Für die ID musst du keine Datei anfordern.**

Im Praxistest zeigte das Konto drei Anlagen. Für zwei ließ sich die Vorschau
öffnen. Für eine Anlage wurde der Export per E-Mail-Code bestätigt und die
zugestellte ZIP-Datei vollständig geprüft. Die drei Tabellen der Excel-Datei
enthielten unter anderem Geräte-ID, IP- und MAC-Adresse, Firmwareversionen und
Ereignisse. **Local Key und Produkt-ID fehlten.** Der Code bestätigte den Export.
Diese Prüfung betrifft den Geräteexport dieser App-Version und keine allgemeine
Datenauskunft.

## Vorhandene Zugangsdaten nutzen

- **Green Electric HVAC läuft bereits.** Behalte den Eintrag. Bei einer neuen
  IP-Adresse öffne dessen Optionen. In v0.1.4 ist der Schlüssel als Pflichtfeld
  vorbelegt. Lass ihn unverändert.
- **Du verwaltest eine andere lokale Integration.** Prüfe zuerst deinen
  Passwortmanager oder die dokumentierte Geräteverwaltung dieser Integration.
  Übernimm ID und Schlüssel nur, wenn beide für genau dieses Gerät vollständig
  vorliegen. Ein Anzeigename allein ist keine sichere Zuordnung.
- **Du hast bereits eine eigene [TinyTuya](https://github.com/jasonacox/tinytuya)-Geräteliste.**
  In einer geschützten `devices.json` gehören `id` und `key` aus demselben Eintrag
  zusammen. Prüfe, ob die Datei zur aktuellen Kopplung gehört. Die Datei enthält
  Geheimnisse. Öffne sie nur lokal und gib sie niemals im Terminal oder in einem
  Supportbericht aus.

Bei einem verdeckten, unvollständigen oder veralteten Schlüssel behalte die
funktionierende Installation. Sichere Home Assistant vor einem Wechsel. Beende
die bisherige lokale Verbindung erst, wenn alle Daten vorliegen. Zwei lokale
Integrationen dürfen dieselbe Anlage nicht gleichzeitig steuern.

## Gerätedetails abfragen

Dieser Weg gilt für Besitzer eines **bereits berechtigten Cloudprojekts**.
Tuya dokumentiert die Felder. Eine vollständige Rückgabe für ein beliebiges
Green-Electric-Konto ist nicht nachgewiesen.

1. Öffne auf der [Tuya Developer Platform](https://platform.tuya.com/) dein
   Projekt. Wähle das passende Rechenzentrum und unter
   [Devices → All Devices](https://developer.tuya.com/en/docs/iot/view-the-device-list?id=Ka47201wc9ohp)
   das zugehörige Asset und die Verfügbarkeitszone. Suche die Anlage und
   übernimm ihre **Device ID**. Vergleiche sie, falls vorhanden, mit der ID
   aus der App. Fehlt die eindeutige Zuordnung, brich hier ab.
2. Öffne **Cloud → [API Explorer](https://developer.tuya.com/en/docs/iot/api-debugging?id=Ka6yniaizeiiu)**.
   Wähle dasselbe Projekt, denselben regionalen Endpunkt und einen bereits
   freigeschalteten Dienst. Nutze **eine** der für dein Projekt erlaubten Abfragen.
3. Trage den jeweiligen Parameter ein und öffne **Submit Request → Debugging Result**.

| Abfrage | Eingabe | Auswertung bei `success: true` |
| --- | --- | --- |
| [Query Device Details](https://developer.tuya.com/en/docs/cloud/3829469013?id=Kcp2l2v9wma0m) · `GET /v2.0/cloud/thing/{device_id}` | `device_id` = Geräte-ID | `result.id`, `result.product_id`, `result.local_key` |
| [Get the device information](https://developer.tuya.com/en/docs/cloud/d00d20c097?id=Kag2xtiyewd3r) · `GET /v1.0/iot-03/devices/{device_id}` | `device_id` = Geräte-ID, sofern genau diese Version freigeschaltet ist | Dieselben drei Felder im Objekt `result` |
| [Get User's Device List](https://developer.tuya.com/en/docs/cloud/ad2823ae46?id=Kconjtzq1vk1q) · `GET /v1.0/users/{uid}/devices` | `uid` = [UID deines verknüpften Kontos](https://developer.tuya.com/en/docs/iot/smart-home-quick-start?id=Kbvwrxn6mngbd) | Suche deine Anlage in der Liste. Lies `id`, `product_id` und `local_key` aus demselben Element `result[i]`. |

**Prüfe vor der Übernahme** die Geräte-ID und die exakte Produkt-ID
`hw50w7qvxluhslkk`. `uid` und `uuid` sind keine Geräte-IDs. Verwende nur
einen vollständigen, aktuellen `local_key`. Die Beispiele in der Dokumentation
sind maskiert. Bei fehlenden Rechten, abgelaufenem Dienst, falschem Gerät oder
fehlendem bzw. maskiertem Schlüssel endet dieser Weg. Die Cloud-Angabe `ip`
ist keine verlässliche LAN-Adresse.

## Offiziellen Zugang erfragen

Der [App-Betreiber](https://qin.tuyacn.com/app-agreement/auto/534/latest/1/2/smart/app/package/534/privacyUrl_1679304392933.html)
nennt **Me → FAQ & Feedback**. Alternativ findest du den aktuellen Kontakt unter
[App-Support bei Google Play](https://play.google.com/store/apps/details?id=com.tcl.smarthome).
Nenne die genaue Modellbezeichnung vom Typenschild, Land und App-Version.
Frage gezielt nach der lokalen Steuerung.

> Wie kann ich für meine eigene Green-Electric-Anlage den aktuellen LAN-Schlüssel
> (Local Key) über mein Konto erhalten? Gibt es für dieses Modell eine
> unterstützte Kontoverknüpfung mit lesendem Zugriff auf die Geräte-ID und den
> vollständigen Schlüssel? Fallen dafür Kosten an?

Gib keine Zugangsdaten mit. Wenn nur Cloud-Steuerung, eine Geräte-ID oder
Zustandsdaten angeboten werden, fehlt weiterhin der Schlüssel für v0.1.4.

## Andere Apps und Datenfreigaben

- **Smart Life oder Tuya Smart.** Tuya unterscheidet die
  [OEM-App-Verknüpfung und die Smart-Life-Kontoverknüpfung](https://developer.tuya.com/en/docs/iot/link-devices?id=Ka471nu1sfmkl).
  Für dieses Green-Electric-Gerät ist keine alternative Kopplung bestätigt.
  Dieselbe Produkt-ID bei einer anderen Marke reicht nicht aus. Ziehe einen
  Wechsel nur mit ausdrücklicher Herstellerbestätigung für die genaue
  Modellvariante und nach eigener Entscheidung zur Neukopplung in Betracht.
  Dabei kann der bisherige Schlüssel ungültig werden.
- **OEM-Partner.** Die [OAuth-Anmeldung](https://developer.tuya.com/en/docs/iot/authorization-code-page-usage?id=Kdkyz44dz6a7r)
  setzt ein Cloudprojekt mit aktivierter Anmeldung für die konkrete App voraus.
  Ein neues leeres Projekt verschafft keinen Zugriff auf die Geräte.
- **Unternehmen in der EU.** [EU Device Data Sharing](https://developer.tuya.com/en/docs/iot/device_data_sharing_usage?id=Kex4vski8ylak)
  erfordert ein verifiziertes Unternehmenskonto, Freigaben durch Nutzer und
  App-Inhaber sowie einen Cloud-Dienst mit möglichen Gebühren. Die Dokumentation
  beschreibt Gerätemeldungen. Eine Ausgabe des Local Keys ist dort nicht belegt.
  [TCLs Datenübersicht](https://www.tcl.com/eu/en/legal/data-act/user-information-on-commercial-air-conditioner)
  nennt Schlüsselinformationen für bestimmte TCD-/TCC-Geräte als nicht verfügbar.
  Diese Aussage gilt für die dort genannten Modelle.

## In Home Assistant einrichten

1. Installiere **Green Electric HVAC** über den
   [Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Cappa83&repository=green-electric-hvac&category=integration)
   ab Home Assistant 2026.11 oder über
   [HACS 2.0 oder neuer](https://my.home-assistant.io/redirect/hacs_repository/?owner=Cappa83&repository=green-electric-hvac&category=integration)
   unter Home Assistant 2026.8 bis 2026.10. Beachte die Neustarthinweise.
2. Schließe die Hersteller-App. Home Assistant muss die LAN-Erkennung der
   Anlage empfangen können. Das gilt auch bei bekannter IP-Adresse.
3. Starte die erste Einrichtung selbst unter **Einstellungen → Geräte & Dienste →
   Integration hinzufügen → [Green Electric HVAC](https://my.home-assistant.io/redirect/config_flow_start/?domain=green_electric)**.
   In v0.1.4 beginnt die Hintergrundsuche erst beim Laden eines Eintrags.

| Feld unter „Lokalen Zugriff einrichten“ | Eingabe |
| --- | --- |
| Geräte-ID | Geräte-ID genau dieser Anlage |
| IP-Adresse oder Hostname | Aktuelle lokale IPv4-Adresse aus dem Router oder ein Name, der auf dieselbe Adresse auflöst |
| Lokaler Schlüssel | Vollständiger Local Key derselben Anlage, unverändert |
| Protokollversion | `auto` belassen |
| Nur abfragen | Zunächst ausgeschaltet lassen |

Bestätige das erkannte **Geräteprofil** und vergib einen **Namen**. Prüfe auf der
Geräteseite, ob die Klima-Entität verfügbar ist und den tatsächlichen Zustand
anzeigt. Wiederhole die Einrichtung mit den jeweils eigenen Daten für jede
weitere Anlage.

- **Gerät nicht unterstützt.** Prüfe LAN-Erkennung, Geräte-ID, lokale Adresse,
  Produkt-ID und das erforderliche Geräteprofil.
- **Verbindung fehlgeschlagen.** Prüfe den aktuellen Schlüssel und konkurrierende
  Verbindungen. Setze die Anlage zur Fehlersuche nicht zurück.

## Was an echten Anlagen geprüft wurde

Ein früheres separates Hilfsprogramm hat die Schlüssel von drei
Green-Electric-Anlagen über das OEM-Konto abgerufen. Alle drei wurden
anschließend lokal eingerichtet und werden per LAN gesteuert. Ein eigenes
Tuya-Cloudprojekt war dafür nicht nötig. Der damalige Ablauf hing von einer
appgebundenen Clientkonfiguration ab. Der
[OEM-Assistent im Entwicklungszweig](OEM-ONBOARDING.md) ist für neue Konten
noch nicht durchgängig an echter Hardware bestätigt.

Home Assistant speichert den Local Key im Konfigurationseintrag. Schütze deine
Backups. Teile weder Schlüssel, Codes, Geräte-IDs, API-Antworten, Exportdateien
noch Screenshots mit solchen Daten. Aktiviere keine Protokollierung von
Anfrageinhalten. Die Steuerung läuft lokal. Die Anlage kann unabhängig davon
weiterhin die Hersteller-Cloud kontaktieren.
