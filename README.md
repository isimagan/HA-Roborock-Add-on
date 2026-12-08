# Roborock Add-ons

A Home Assistant custom integration that adds optional helper entities to devices from Home Assistant's built-in Roborock integration.

## Prerequisite

Set up Home Assistant's built-in **Roborock** integration first.

## Install with HACS

1. Open HACS and choose **Custom repositories**.
2. Add `https://github.com/isimagan/HA-Roborock-Add-on` as **Integration**.
3. Download **Roborock Add-ons** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration**.
5. Search for **Roborock Add-ons**.
6. Select a vacuum from the built-in Roborock integration, choose its extra entities, and complete setup.

Add **Roborock Add-ons** again for each additional vacuum you want to configure. Each vacuum has its own settings, and its add-on entities appear on its existing device page. No YAML configuration is required.

To change the enabled entities later, open **Configure** on that vacuum's **Roborock Add-ons** entry.

## Upgrade from 0.4.2 or earlier

1. Update **Roborock Add-ons** in HACS and restart Home Assistant.
2. Open **Settings → Devices & services → Roborock Add-ons**.
3. Open the three-dot menu for the existing entry, choose **Reconfigure**, and select the vacuum that should keep the add-ons.

The old entry waits for your selection after the restart. The selected vacuum keeps its existing add-on entity IDs and enabled-entity settings. Add-on entities for the other vacuums are removed from the old entry. To enable add-ons for a second vacuum, use **Add integration → Roborock Add-ons** and select that vacuum. No reinstall is needed.

## Available entities

- **Fan speed** (`select`, configuration) — lists the speeds supported by the vacuum and converts names such as `max_plus` to `Max+`.
- **Cleaning count** (`select`, configuration) — selects one or two passes for the next cleaning and reports the robot's actual repeat value. Changes made in the Roborock app normally appear within 10 seconds.
- **Off-peak** (`binary_sensor`) — on while the configured Roborock off-peak period is active.
- **Water equipment** (`binary_sensor`) — on when the water box or mop is not attached, or when the water tank is empty. It uses `mdi:water-off` when there is a problem and `mdi:water` otherwise. Its `mop`, `waterbox`, and `water` attributes show which equipment is available.
- **Charging status** (`sensor`) — reports `Charged`, `Charge pending`, or `Charging`.
- **Stop before dock** (`switch`, configuration) — when armed, stops the vacuum as soon as it starts returning to the dock, then turns itself off. It also turns itself off if the vacuum reaches the dock.
- **Daily cleaning** (`switch`, configuration) — turns on at 03:00 Home Assistant time and turns off when the Roborock Status sensor goes from Cleaning to Returning home. Segment, zoned, and spot cleaning leave the switch as it was. Enable the Roborock Status sensor if needed. The switch tracks whether a full cleaning is due.

The Roborock off-peak switch and start/end time entities are disabled by default in some Home Assistant versions. Enable those source entities on the Roborock device page before using the off-peak or charging-status add-ons.

The original specifications are documented in [Sensors to add.md](Sensors%20to%20add.md).
