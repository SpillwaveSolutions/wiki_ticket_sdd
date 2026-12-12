# Nightly compaction fails at commit on doc metadata drift (56 runs since Oct 17)

`01M9NJ76VPRRDQHHP9TTBQ394S` · task/bug · **in-progress**

The nightly worklog-compact job has failed every night since Oct 17 because the pre-commit hook reports doc metadata drift (worklog ia-normalize) after compaction regenerates derived docs.
