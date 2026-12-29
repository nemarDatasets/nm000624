[![DOI](https://img.shields.io/badge/DOI-10.82901%2Fnemar.nm000624-blue)](https://doi.org/10.82901/nemar.nm000624)

# A tight relationship between BOLD fMRI activation/deactivation and increase/decrease in single neuron responses in human association cortex

This is a derivative (preprocessed) intracranial dataset: the original authors band-pass filtered and segmented the signals before release.
It holds microwire recordings from 2 epilepsy patients (CHRU Nancy) with intracerebral electrodes in the fusiform gyrus,
recorded during a fast periodic visual stimulation face localizer (6 Hz objects, a face every 5th image = 1.2 Hz).

## Source

- Dataset record: OSF project hnafv, https://osf.io/hnafv/, declared there as CC-BY-4.0. OSF projects carry no version number, so `SourceDatasets` gives the project's last-modified date, 2025-04-04.
- Paper: Laurent M.-A. et al. (2025), eLife, https://doi.org/10.7554/eLife.104779.
- The dataset DOI written in the source release's own metadata did not resolve when checked on 2026-12-25, so it is not repeated here. The OSF URL is the reference.

## Scope

- Converted: all 11 face-localizer microwire runs of the release, 4 from `sub-01` and 7 from `sub-02`. Total 0.402 h.
- Not converted: the fMRI and anatomical MRI part of the release. The original Letswave `.mat`/`.lw6` files are not shipped here.

## Processing before release

The authors imported the Blackrock .ns5 files in Letswave 6, band-pass filtered them at 300-6000 Hz, and cut each
stimulation sequence from 2 s after its onset, a whole number of 1.2 Hz cycles; each deposited segment lasts 65.83 s.
The paper gives a 30 kHz acquisition rate and a 0.3-7500 Hz band-pass at recording (Blackrock Microsystems amplifier).
The deposited sampling rate is also 30000 Hz.

## Conversion

Each source run became one BrainVision run with 2 sequence segments joined end to end, with a New Segment marker at each start.
Samples are stored as 32-bit floats with no further filtering, re-referencing or resampling. No scaling was applied.
`events.tsv` lists the segments and the trigger codes from the Letswave headers. The release does not define those codes.
No contact coordinates are released.

## Signal units

The source README, the Letswave headers and the paper do not state the unit of the deposited values, so the unit is `n/a` in
every `channels.tsv` and BrainVision header. The numbers are exactly those in the source files. As a guide only: in the first
sequence of run-01 of each participant, the channel standard deviations lie between 5.8 and 9.5. Confirm the scale with the
authors before using absolute amplitudes. Versions up to 1.0.5 labelled the values uV, which was an assumption.
Some readers treat channels without a voltage unit as miscellaneous; `channels.tsv` gives their type as `SEEG`.

## Recordings

- 2 participants, 0 sessions, 11 recordings.

| recording | channels | sampling rate (Hz) |
|---|---:|---:|
| `sub-01` run-01 | 8 | 30000 |
| `sub-01` run-02 | 8 | 30000 |
| `sub-01` run-03 | 8 | 30000 |
| `sub-01` run-04 | 8 | 30000 |
| `sub-02` run-01 | 8 | 30000 |
| `sub-02` run-02 | 8 | 30000 |
| `sub-02` run-03 | 8 | 30000 |
| `sub-02` run-04 | 8 | 30000 |
| `sub-02` run-05 | 8 | 30000 |
| `sub-02` run-06 | 8 | 30000 |
| `sub-02` run-07 | 8 | 30000 |

## Participant overlap

Other intracranial datasets from the same hospital may include the same 2 patients. The labels are not comparable, so do not add subject counts together.

## Ethics

Quoted from the Methods of the paper: "The participants gave written informed consent to participate in the study (REUNIE, 2015-A01951-48), which was approved by a national ethical committee (CPP Est III, N°16.02.01)."

## Licence

CC-BY-4.0, as declared by the OSF project. Anyone may reuse the data under those terms with attribution.
Early versions of this deposit carried an access note calling it a private copy that was not to be published. The note came from
the text used while the deposit was a private draft. It did not come from the authors or the OSF project, and it no longer applies.

## Directory layout

```text
.gitattributes
CHANGES
LICENSE
README
dataset_description.json
participants.tsv
participants.json
task-facelocalizer_events.json
code/
derivatives/neuralreport/
sub-01/ieeg/
sub-02/ieeg/
```

`derivatives/neuralreport/` holds an automated metadata and timing report. It does not assess stimulus responses.
