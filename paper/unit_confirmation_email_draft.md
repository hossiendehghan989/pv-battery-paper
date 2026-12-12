# DRAFT — unit/timestamp confirmation request to dataset authors

**Status: prepared 2026-12-12, NOT sent.** Sending is Hossein's decision.
Suggested recipients (from the Data in Brief article's Contributor
Information): corresponding author Prof. Zita Vale <zav@isep.ipp.pt>, cc
first author Dr. Tayenne Dias de Lima <tdl@isep.ipp.pt>.
Evidence background: `revision/unit_contract_evidence.md`.

---

**Subject:** Clarification request — units, scale, and timestamp convention
in "Dataset for daily energy management" (Zenodo 10.5281/zenodo.15394961)

Dear Professor Vale and Dr. de Lima,

I am using your open dataset *Dataset for daily energy management:
Renewable generation, consumption, and storage* (v1.1, Zenodo
10.5281/zenodo.15394961; Data in Brief 61, 111717) in a study of
protocol-aware probabilistic forecasting for PV–battery systems, and I
would be grateful for a short clarification of the measurement contract
for the 2023 hourly sheet, so that I cite the data correctly.

I noticed that the Zenodo description labels the annual hourly renewable
generation and consumption as kWh, while the sheet description and the
Data in Brief article label the same columns kW. The delivered values
reach maxima of 5,429 (PV generation) and 11,866 (consumption), which —
given the 7.5 kW PV peak documented for the GECAD building — I have
interpreted as watts (or watt-hours) and divided by 1,000. Before
finalising the manuscript, I would like to confirm:

1. **Unit and scale.** Are the PV generation and consumption values in
   watts (so that 5,429 corresponds to 5.429 kW), or in another unit/scale?
2. **Quantity recorded.** Does each hourly value represent the average
   power over the hour, the energy consumed/generated during the hour
   (Wh), or an instantaneous sample?
3. **Aggregation.** The building SCADA meters are described elsewhere as
   reading every 10 seconds. How were the hourly values aggregated from
   the sub-hourly readings, and how were missing or zero readings treated?
4. **Timestamp convention.** Does each timestamp mark the start or the end
   of the hourly interval?
5. **Timestamp clock.** Are the timestamps in Europe/Lisbon local time
   (with daylight-saving changes), in UTC, or on a fixed offset? I ask
   because the price column aligns exactly with the OMIE Portugal
   delivery-period sequence on fixed UTC+1 labels, and I want to be sure
   the PV and consumption columns share that clock rather than local time,
   which would shift them by one hour against the prices during summer.

One related check: under my working interpretation the PV series sums to
about 6,263 kWh for 2023, i.e. roughly 835 kWh per kWp against the 7.5 kW
peak. If the installed capacity in 2023, the metering boundary, or any
extended outage differed from the documented configuration, that would
help me interpret the yield correctly.

Thank you for making the dataset openly available, and for any guidance
you can share. I am happy to cite your clarification in the manuscript's
data-provenance section, with your permission.

Kind regards,
[Name]
[Affiliation]
[Contact]
