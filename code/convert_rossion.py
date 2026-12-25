#!/usr/bin/env python3
"""Public OSF hnafv microwire face-localizer recordings from the 2025 eLife release
-> BIDS-iEEG draft. Downloads the public run files first. NO upload.

Source: per participant sub-0X/ieeg/sub-0X_task-facelocalizer_run-0Y_ieeg.{mat,lw6} (Letswave 6). README: microwire
contacts (Blackrock .ns5), band-pass 300-6000 Hz, each stimulation sequence segmented from 2 s after onset to ~65 s
(integer number of 1.2 Hz face cycles). data dims (MATLAB): epochs x channels x 1 x 1 x 1 x time. The .lw6 header gives
xstep (1/fs), channel labels and events. Written as one epoched BrainVision run per source file (New Segment per
sequence). fMRI files of the release are not converted (not iEEG)."""
import glob, json, os, shutil, sys, urllib.request, time
import numpy as np, h5py, scipy.io as sio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bv import wtsv, wjson, write_brainvision, signal_test

R = "."
D = "scratch/rossion-fg-microwire"
F = f"{D}/files"; OUT = f"{D}/bids_draft"; TASK = "facelocalizer"


def osf_list(node):
    out = []
    def walk(u, pre=""):
        while u:
            j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "BIDS-iEEG converter"}), timeout=60))
            for it in j["data"]:
                a = it["attributes"]
                if a["kind"] == "folder":
                    walk(it["relationships"]["files"]["links"]["related"]["href"], pre + a["name"] + "/")
                else:
                    out.append((it["links"]["download"], pre + a["name"], a.get("size") or 0))
            u = j["links"].get("next")
    walk(f"https://api.osf.io/v2/nodes/{node}/files/osfstorage/")
    return out


def fetch(u, p, size):
    if os.path.exists(p) and os.path.getsize(p) == size:
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "BIDS-iEEG converter"}), timeout=300) as r, open(p + ".part", "wb") as f:
                shutil.copyfileobj(r, f, 8 << 20)
            os.replace(p + ".part", p)
            if os.path.getsize(p) == size: return
        except Exception as e:
            print("fetch retry", p, e, flush=True); time.sleep(15)
    raise RuntimeError("fetch failed " + p)


def header(p):
    m = sio.loadmat(p, squeeze_me=True, struct_as_record=False)
    h = m["header"]
    labels = [str(c.labels) for c in np.atleast_1d(h.chanlocs)]
    ev = [dict(code=str(e.code), latency=float(e.latency), epoch=int(e.epoch)) for e in np.atleast_1d(getattr(h, "events", []))] if hasattr(h, "events") else []
    return dict(xstep=float(h.xstep), xstart=float(h.xstart), datasize=[int(v) for v in np.atleast_1d(h.datasize)], labels=labels, events=ev)


def main():
    if os.path.exists(f"{OUT}/.nemar"):
        sys.exit("REFUSE: tree has .nemar")
    fl = osf_list("hnafv")
    for u, n, s in fl:
        if "/ieeg/" in n or n in ("participants.tsv", "README.txt", "dataset_description.json"):
            fetch(u, f"{F}/{n}", s)
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT, mode=0o700)
    rep = {"runs": []}; subs = set()
    for mat in sorted(glob.glob(f"{F}/sub-*/ieeg/*_ieeg.mat")):
        base = os.path.basename(mat)[:-len("_ieeg.mat")]; sub = base.split("_")[0]; subs.add(sub)
        h = header(mat[:-4] + ".lw6")
        with h5py.File(mat, "r") as f:
            x = f["data"][()]  # h5 order: time,1,1,1,ch,epoch
        x = np.squeeze(x, axis=(1, 2, 3)) if x.ndim == 6 else x
        nt, nch, nep = x.shape
        fs = 1.0 / h["xstep"]
        assert len(h["labels"]) == nch, (len(h["labels"]), nch)
        data = np.ascontiguousarray(np.concatenate([x[:, :, e].T for e in range(nep)], axis=1)).astype(np.float64)
        d = f"{OUT}/{sub}/ieeg"; os.makedirs(d, exist_ok=True)
        names = [l.replace(" ", "") or f"ch{i + 1}" for i, l in enumerate(h["labels"])]
        back = write_brainvision(d, base + "_ieeg", data, fs, names, nt, nep, unit="n/a",
                                 comment=f"OSF project hnafv: epoched microwire trace (300-6000 Hz), {nep} sequences of {nt} samples", tool="bids-brainvision")
        rt = float(np.max(np.abs(back - data.astype(np.float32))))
        del back
        wtsv(f"{d}/{base}_channels.tsv", ["name", "type", "units", "low_cutoff", "high_cutoff", "sampling_frequency", "group", "status", "description"],
             [[n, "SEEG", "n/a", 300, 6000, fs, "microwire", "good", "microwire contact (Letswave label); the source release does not state units"] for n in names])
        if not os.path.exists(f"{d}/{sub}_electrodes.tsv"):
            wtsv(f"{d}/{sub}_electrodes.tsv", ["name", "x", "y", "z", "size", "group"], [[n, "n/a", "n/a", "n/a", "n/a", "microwire"] for n in names])
            wjson(f"{d}/{sub}_coordsystem.json", {"iEEGCoordinateSystem": "Other", "iEEGCoordinateUnits": "n/a",
                  "iEEGCoordinateSystemDescription": "No contact coordinates are released; microwires in the lateral or medial fusiform gyrus (participants.tsv micro_location = hemisphere)."})
        ev = []
        for e in range(nep):
            ev.append([round(e * nt / fs, 6), round(nt / fs, 6), "sequence", e * nt, e + 1, round(h["xstart"], 6)])
        for k in h["events"]:
            if 1 <= k["epoch"] <= nep:
                ev.append([round((k["epoch"] - 1) * nt / fs + (k["latency"] - h["xstart"]), 6), 0, "event:" + k["code"][:40], int(round((k["epoch"] - 1) * nt + (k["latency"] - h["xstart"]) * fs)), k["epoch"], "n/a"])
        ev.sort(key=lambda r: r[0])
        wtsv(f"{d}/{base}_events.tsv", ["onset", "duration", "trial_type", "sample", "sequence", "source_xstart_s"], ev)
        wjson(f"{d}/{base}_ieeg.json", {
            "TaskName": TASK, "TaskDescription": "Fast periodic visual stimulation face localizer: images of objects at 6 Hz with faces every 5th image (1.2 Hz), ~70-s sequences (Laurent et al. 2025).",
            "Instructions": "n/a (see paper)", "SamplingFrequency": fs, "PowerLineFrequency": 50,
            "SoftwareFilters": {"bandpass": {"low_hz": 300, "high_hz": 6000}}, "Manufacturer": "Blackrock Microsystems", "HardwareFilters": {"bandpass": {"low_hz": 0.3, "high_hz": 7500}},
            "RecordingType": "epoched", "EpochLength": nt / fs, "RecordingDuration": data.shape[1] / fs,
            "SEEGChannelCount": nch, "ECOGChannelCount": 0, "EEGChannelCount": 0, "EOGChannelCount": 0, "ECGChannelCount": 0, "EMGChannelCount": 0,
            "MiscChannelCount": 0, "TriggerChannelCount": 0, "iEEGReference": "Each electrode carries 8 recording microwires and one reference microwire (paper Methods); the release does not state the reference of the deposited signals", "iEEGGround": "n/a",
            "iEEGPlacementScheme": "microwires/micro-contacts in the fusiform gyrus (lateral or medial FG)", "ElectricalStimulation": False,
            "SubjectArtefactDescription": f"{nep} sequence segments (from 2 s after sequence onset, ~{nt / fs:.1f} s each) concatenated; New Segment marker per segment."})
        st = signal_test(data[:, :200000], fs)
        rec = dict(file=base, n_channels=nch, n_epochs=nep, fs=fs, epoch_s=nt / fs, file_s=data.shape[1] / fs, n_events=len(h["events"]), roundtrip_max_abs_err=rt, stats=st,
                   spot=[{"seq": e, "ch": names[c], "sample": i, "value": float(x[i, c, e])} for e, c, i in ((0, 0, 0), (nep - 1, nch - 1, nt - 1))])
        rep["runs"].append(rec); print("RUN", json.dumps(rec), flush=True)
        del x, data
    shutil.copyfile(f"{F}/participants.tsv", f"{OUT}/participants.tsv")
    wjson(f"{OUT}/participants.json", {"age": {"Description": "age (years), as released"}, "sex": {"Description": "sex as released"},
          "handedness": {"Description": "handedness as released"}, "micro_location": {"Description": "hemisphere of the microelectrode (l/r), as released"}})
    wjson(f"{OUT}/dataset_description.json", {
        "Name": "A tight relationship between BOLD fMRI activation/deactivation and increase/decrease in single neuron responses in human association cortex",
        "BIDSVersion": "1.10.0", "DatasetType": "derivative", "License": "CC-BY-4.0",
        "Authors": ["Marie-Alphee Laurent", "Corentin Jacques", "Xiaoqian Yan", "Pauline Jurczynski", "Sophie Colnat-Coulbois", "Louis Maillard", "Steven Le Cam", "Radu Ranta", "Benoit R. Cottereau", "Laurent Koessler", "Jacques Jonas", "Bruno Rossion"],
        "HowToAcknowledge": "Cite Laurent M.-A. et al. (2025) A tight relationship between BOLD fMRI activation/deactivation and increase/decrease in single neuron responses in human association cortex, eLife, doi:10.7554/eLife.104779, and the OSF project https://osf.io/hnafv/.",
        "ReferencesAndLinks": ["https://osf.io/hnafv/", "https://doi.org/10.7554/eLife.104779"],
        "SourceDatasets": [{"URL": "https://osf.io/hnafv/", "Version": "2025-04-04"}],
        "GeneratedBy": [{"Name": "convert_rossion.py", "Description": "Letswave .mat/.lw6 to epoched BrainVision conversion"}]})
    file_h = sum(r["file_s"] for r in rep["runs"]) / 3600
    open(f"{OUT}/README", "w").write(f"""# A tight relationship between BOLD fMRI activation/deactivation and increase/decrease in single neuron responses in human association cortex

Source: OSF project hnafv (licence on OSF: CC-BY 4.0), released with the paper doi:10.7554/eLife.104779 (CHRU Nancy).
{len(subs)} epilepsy patients implanted with intracerebral electrodes carrying microwires in the fusiform gyrus; fast
periodic visual stimulation face localizer (6 Hz objects, faces every 5th image = 1.2 Hz).

Preprocessing by the authors (release README): Blackrock .ns5 imported in Letswave 6, band-pass 300-6000 Hz, each
stimulation sequence cut from 2 s after its onset to ~65 s (integer number of 1.2 Hz cycles). No other transform.
These are spike-band voltage traces (symmetric, zero-mean), not envelopes. Units are not stated; written as n/a.
Each source run file -> one epoched run here ({len(rep['runs'])} runs), sequences concatenated with New Segment markers.
Letswave events (if any) are listed in events.tsv. The fMRI part of the release is not included.

Total time {file_h:.3f} h.
""")
    open(f"{OUT}/.bidsignore", "w").write("code/\n")
    os.makedirs(f"{OUT}/code", exist_ok=True); shutil.copyfile(os.path.abspath(__file__), f"{OUT}/code/convert_rossion.py")
    rep.update(n_subjects=len(subs), n_recordings=len(rep["runs"]), file_hours=file_h)
    wjson(f"{D}/conversion_report.json", rep)
    print("SUMMARY", json.dumps({k: v for k, v in rep.items() if k != "runs"}))
    print("CONVERT_OK" if all(r["roundtrip_max_abs_err"] < 1e-3 for r in rep["runs"]) else "CONVERT_CHECK_FAIL")


if __name__ == "__main__":
    main()
