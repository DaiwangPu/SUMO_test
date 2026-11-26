$ErrorActionPreference = 'Stop'

$scenarioRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $scenarioRoot
try {
    netconvert `
        --node-files network.nod.xml `
        --edge-files network.edg.xml `
        --connection-files network.con.xml `
        --tllogic-files network.tll.xml `
        --output-file network.net.xml `
        --no-turnarounds true

    if ($LASTEXITCODE -ne 0) {
        throw "netconvert failed with exit code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
