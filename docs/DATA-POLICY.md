# Public data and attribution

This non-commercial educational replay uses the following sources under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep attribution, links and modification notices with exports.

- [Ember European wholesale prices](https://ember-energy.org/data/european-wholesale-electricity-price-data/) from ENTSO-E, [Ember licence](https://ember-energy.org/creative-commons/). Hourly country series may contain upstream interpolation. Italy is a country series, not a specific border zone.
- [Energy-Charts.info, Fraunhofer ISE](https://api.energy-charts.info/) public_power and cbpf, Greek load and generation in MW and physical flows in GW. Positive is import. The price endpoint is not used.
- [Open-Meteo](https://open-meteo.com/en/docs/previous-runs-api) archived previous_day2 forecasts at six Greek grid points listed in chronos.py. [Free service terms](https://open-meteo.com/en/terms) restrict API use to non-commercial purposes. Review provider terms before commercial use.

Changes include country and variable selection, UTC alignment, rounding, statistical transformations, model fitting and simulation. The dashboard embeds input links and file hashes. Raw downloads, databases, secrets and private files are excluded. The separate legacy demo/synthetic.html is generated entirely from synthetic observations.
