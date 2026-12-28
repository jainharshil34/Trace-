# Pass --tests to include backend, TypeScript, build and browser regressions.
& "$PSScriptRoot\scripts\run-local.bat" verify @args
exit $LASTEXITCODE
