"""Licence rows: what each data source's terms allow. The curated store (#9) seeds from these."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Licence:
    licence_id: str
    name: str
    terms_url: str
    redistribute: bool
    show_to_customer: bool
    ml_training: bool
    attribution: str


LICENCES = {
    licence.licence_id: licence
    for licence in [
        # SMARD: CC BY 4.0, attribution "Bundesnetzagentur | SMARD.de".
        Licence(
            licence_id="CC-BY-4.0",
            name="Creative Commons Attribution 4.0 International",
            terms_url="https://www.smard.de/en/datennutzung",
            redistribute=True,
            show_to_customer=True,
            ml_training=True,
            attribution="Bundesnetzagentur | SMARD.de",
        ),
        # regelleistung.net has no open licence: reproduction needs the German TSOs' prior
        # written permission unless authorised by law. Kept internal until permission is granted.
        Licence(
            licence_id="regelleistung-net-terms",
            name="regelleistung.net terms of use (50Hertz, Amprion, TenneT, TransnetBW)",
            terms_url="https://www.regelleistung.net/en-us/Imprint",
            redistribute=False,
            show_to_customer=False,
            ml_training=False,
            attribution="Source: regelleistung.net (German TSOs)",
        ),
    ]
}
