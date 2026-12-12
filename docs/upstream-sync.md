# Upstream sync procedure

This repository is the controlled Railway source for Hermes. It vendors a specific upstream `NousResearch/hermes-agent` commit, pinned by branch plus 40-hex SHA, and layers the Railway wrapper on top. Do not bump upstream by editing only the ref: the vendored tree, `Dockerfile` ref, and `railway-source.json` must describe the same upstream commit.

## 1. Choose and pin the upstream commit

```bash
git clone https://github.com/NousResearch/hermes-agent /tmp/hermes-upstream
git -C /tmp/hermes-upstream fetch origin main
git -C /tmp/hermes-upstream checkout main
UPSTREAM_COMMIT=$(git -C /tmp/hermes-upstream rev-parse HEAD)
```

Pin a branch plus an exact 40-hex commit; do not use a tag-shaped ref. This deployment records `ref: "main"` alongside the full commit SHA because a tag-shaped ref activates upstream release assertions (`expected_sqlite`, `base_version`) that break this fork. Record the branch name and the exact 40-character commit.

## 2. Re-vendor the upstream tree

Copy the upstream checkout into a clean branch of this repository while preserving the Railway-owned overlay:

- `Dockerfile`
- `server.py`
- `start.sh`
- `railway.toml`
- `requirements.txt`
- `template_helpers/`
- `templates/`
- `railway_tests/`
- `railway-runtime-seeds/`
- `railway-source.json`
- `.github/workflows/railway-validation.yml`
- fork-owned scripts: `scripts/gen_readme_provenance.py`, `scripts/export_runtime_seed.py`
- Railway-specific documentation and README content

A typical `rsync` invocation is:

```bash
rsync -a --delete \
  --exclude='.git/' \
  --exclude='.github/workflows/' \
  --exclude='Dockerfile' \
  --exclude='README.md' \
  --exclude='.env.example' \
  --exclude='server.py' \
  --exclude='start.sh' \
  --exclude='railway.toml' \
  --exclude='requirements.txt' \
  --exclude='template_helpers/' \
  --exclude='templates/' \
  --exclude='railway_tests/' \
  --exclude='railway-runtime-seeds/' \
  --exclude='railway-source.json' \
  --exclude='scripts/gen_readme_provenance.py' \
  --exclude='scripts/export_runtime_seed.py' \
  --exclude='docs/' \
  --exclude='CHANGELOG.railway.md' \
  --exclude='AGENTS.md' \
  /tmp/hermes-upstream/ /path/to/Hermes-agent/
```

Then refresh the upstream reference copies explicitly:

```bash
cp /tmp/hermes-upstream/README.md README.hermes-upstream.md
cp /tmp/hermes-upstream/Dockerfile Dockerfile.hermes-upstream
cp /tmp/hermes-upstream/.env.example .env.hermes-upstream.example
```

Review upstream changes to shared files rather than blindly overwriting Railway-specific behavior. Upstream-only development workflows remain intentionally excluded; this repository keeps only the Railway validation workflow.

## 3. Update the two pins together

In `Dockerfile`, update:

```dockerfile
ARG HERMES_REF=main
```

In `railway-source.json`, update `upstream.ref`, `upstream.version`, and `upstream.commit` to the same branch/commit selected in step 1. Keep `railway_template` pinned to the reviewed Railway template commit unless the wrapper itself is intentionally being advanced.

Then run `python3 scripts/gen_readme_provenance.py` to re-render README.md's provenance claims from the recorded pin; `railway_tests/test_readme_provenance.py` fails the suite when the two drift apart.

The mismatch check is a provenance guard, not an inconvenience: the Docker build must fail when `ARG HERMES_REF` and `railway-source.json.upstream.ref` disagree, or when the upstream commit is missing/malformed. Never bypass it by editing generated install stamps or provenance metadata.

## 4. Validate before opening the sync PR

```bash
python -m pip install -r requirements.txt python-dotenv ruamel.yaml ruff
python -m unittest discover -s railway_tests -v
ruff check template_helpers/build_hermes_image.py railway_tests/test_controlled_source.py
docker build --check .
docker build -t hermes-railway:ci .
```

The controlled-source tests must pass, including `test_source_provenance_matches_docker_ref`. A successful real image build is the final confirmation that the provenance guard accepted the synchronized pins and that the vendored source assembles without cloning mutable upstream code at image time.
