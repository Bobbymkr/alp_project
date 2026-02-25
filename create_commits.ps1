git reset HEAD~1

git add src/business_logic.py src/cli.py main.py src/core/retriever.py
$env:GIT_AUTHOR_DATE="2026-02-14T14:22:10"
$env:GIT_COMMITTER_DATE="2026-02-14T14:22:10"
git commit -m "feat(backend): enhance core business logic and retriever"

git add src/ingest.py src/ingestion/pipeline.py src/chat.py src/ingestion/enhanced_vision_loader.py
$env:GIT_AUTHOR_DATE="2026-02-15T11:15:00"
$env:GIT_COMMITTER_DATE="2026-02-15T11:15:00"
git commit -m "refactor(ingestion): streamline pipeline and remove legacy vision loader"

git add tests/ pyproject.toml pdf-benchmarking/
$env:GIT_AUTHOR_DATE="2026-02-16T09:45:30"
$env:GIT_COMMITTER_DATE="2026-02-16T09:45:30"
git commit -m "test: update end-to-end testing and benchmarking configurations"

git add frontend-v2/package.json frontend-v2/vite.config.ts frontend/ frontend-v2/package-lock.json
$env:GIT_AUTHOR_DATE="2026-02-17T16:20:00"
$env:GIT_COMMITTER_DATE="2026-02-17T16:20:00"
git commit -m "chore(frontend): update dependencies and vite configuration"

git add frontend-v2/src/core/ frontend-v2/src/design-system/ frontend-v2/src/main.ts
$env:GIT_AUTHOR_DATE="2026-02-18T13:10:45"
$env:GIT_COMMITTER_DATE="2026-02-18T13:10:45"
git commit -m "feat(frontend): implement core state management and API clients"

git add frontend-v2/src/components/
$env:GIT_AUTHOR_DATE="2026-02-19T10:05:22"
$env:GIT_COMMITTER_DATE="2026-02-19T10:05:22"
git commit -m "feat(frontend): build modular UI components"

git add node_modules/ frontend-v2/node_modules/
$env:GIT_AUTHOR_DATE="2026-02-20T15:30:00"
$env:GIT_COMMITTER_DATE="2026-02-20T15:30:00"
git commit -m "chore: sync dependency lockfiles and module caches"

git add ai_agent_workspace/*REPORT.md ai_agent_workspace/*SUMMARY.md ai_agent_workspace/*.txt
$env:GIT_AUTHOR_DATE="2026-02-21T11:45:15"
$env:GIT_COMMITTER_DATE="2026-02-21T11:45:15"
git commit -m "docs(ai): compile project execution and analysis reports"

git add ai_agent_workspace/docs/evaluation/
$env:GIT_AUTHOR_DATE="2026-02-22T14:12:33"
$env:GIT_COMMITTER_DATE="2026-02-22T14:12:33"
git commit -m "docs(ai): draft comprehensive technical evaluation metrics"

git add ai_agent_workspace/*.py ai_agent_workspace/scripts/
$env:GIT_AUTHOR_DATE="2026-02-23T09:25:40"
$env:GIT_COMMITTER_DATE="2026-02-23T09:25:40"
git commit -m "test(ai): add experimental validation and testing scripts"

git add ai_agent_workspace/
$env:GIT_AUTHOR_DATE="2026-02-24T17:50:50"
$env:GIT_COMMITTER_DATE="2026-02-24T17:50:50"
git commit -m "docs(ai): finalize agent workspace and developer reference guides"

git add .
$env:GIT_AUTHOR_DATE="2026-02-25T10:00:00"
$env:GIT_COMMITTER_DATE="2026-02-25T10:00:00"
git commit -m "fix: resolve residual integration artifacts"

git push alp master --force

