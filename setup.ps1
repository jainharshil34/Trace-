# Uses the same installer as setup.bat; does not alter execution policy.
& "$PSScriptRoot\scripts\run-local.bat" setup @args
exit $LASTEXITCODE
