# C12-R — Lifetime learning and constitutive energetic cost

[Research overview](../../../README.md) · [Study report](../../docs/research_knowledge/C12-R.md) · [Scientific acceptance](../../docs/research_knowledge/evidence/C12-R/SCIENTIFIC_ACCEPTANCE.md) · [Protocol](PROTOCOL.md) · [Design](DESIGN.csv)

C12-R reconstructs a documented C12 design whose original execution evidence is unavailable. Study A confirms two C11-B contrasts on distinct documented seed labels; Study B is exploratory, isolating constitutive overhead at fixed sensing. Earlier C12 outcomes were known before reconstruction. This is not an independent replication of C12. See the study report for estimates, uncertainty, negative results and limitations.

## Implementation and reproduction

The source files and design are unchanged from the archived implementation. Requirements: Linux, GCC with C++20, Python 3, NumPy, SciPy and Matplotlib, little-endian binary encoding. The original C08 and C11 model/audit dependencies are in adjacent folders. See [validation disposition](validation/VALIDATION.md) and [resource projection](validation/RESOURCE_PROJECTION.md). Original private checkpoint identifiers are in [technical provenance](../../docs/PUBLIC_TECHNICAL_PROVENANCE.md). The public protocol is editorially curated; original lock hashes refer to private originals.

To perform a non-evaluation smoke check from this directory, use a fresh scratch directory:

```sh
scratch=$(mktemp -d)
g++ -std=c++20 -O2 driver.cpp -o "$scratch/driver"
python run.py A smoke "$scratch/A" "$scratch/driver"
python analysis.py "$scratch/A/audit" "$scratch/A/analysis" A --smoke
python run.py B smoke "$scratch/B" "$scratch/driver"
python analysis.py "$scratch/B/audit" "$scratch/B/analysis" B --smoke
```

Smoke data are validation only. For exact evaluation reproduction, use the locked `execute.sh` wrapper in an explicitly approved reproduction context, with new output directories, its `C12_R_EVALUATION_RELEASE=APPROVED` guard and the documented resource constraints. It uses the original evaluation labels and is a rerun, not a fresh-seed replication. Preserve any discrepancies. Do not overwrite existing evidence. [Separate ledger reconstruction](../../docs/research_knowledge/evidence/C12-R/reconstruct.py) requires the full raw and audit archives, which are preserved separately and are not included in this public tree. The integrated tables and per-world reconstructions are public; the [evidence catalogue](../../docs/research_knowledge/EVIDENCE.md) identifies full archive digests.
