$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$src = Join-Path $root 'src'
$build = Join-Path $root 'build'
$classes = Join-Path $build 'classes'
$inputDir = Join-Path $build 'package-input'
$dist = Join-Path $root 'dist'
$javacCommand = Get-Command javac.exe -ErrorAction SilentlyContinue
if (-not $javacCommand) { throw 'JDK 17 or later is required. Add javac.exe, jar.exe, and jpackage.exe to PATH.' }
$jdkBin = Split-Path -Parent $javacCommand.Source
$javac = Join-Path $jdkBin 'javac.exe'
$jar = Join-Path $jdkBin 'jar.exe'
$jpackage = Join-Path $jdkBin 'jpackage.exe'

foreach ($tool in @($javac, $jar, $jpackage)) {
    if (-not (Test-Path $tool)) { throw "Required JDK tool not found: $tool" }
}
if (Test-Path $build) { Remove-Item -LiteralPath $build -Recurse -Force }
New-Item -ItemType Directory -Force -Path $classes, $inputDir, $dist | Out-Null

$sources = Get-ChildItem -LiteralPath $src -Filter '*.java' -Recurse | ForEach-Object { $_.FullName }
if (-not $sources) { throw 'No Java source files were found.' }
& $javac -encoding UTF-8 -Xlint:all -d $classes $sources
if ($LASTEXITCODE -ne 0) { throw 'Java compilation failed.' }
& $jar --create --file (Join-Path $inputDir 'libra-circulate.jar') --main-class library.LibraryApp -C $classes .
if ($LASTEXITCODE -ne 0) { throw 'JAR creation failed.' }

if (Test-Path (Join-Path $dist 'LibraCirculate')) { Remove-Item -LiteralPath (Join-Path $dist 'LibraCirculate') -Recurse -Force }
if (Test-Path (Join-Path $dist 'LibraCirculate-Windows-x64.zip')) { Remove-Item -LiteralPath (Join-Path $dist 'LibraCirculate-Windows-x64.zip') -Force }
& $jpackage --type app-image --name LibraCirculate --input $inputDir --dest $dist `
    --main-jar libra-circulate.jar --main-class library.LibraryApp --app-version 1.0 `
    --vendor 'Library Circulation Project' --description 'Library Book Circulation and Fine Calculation System' --win-console
if ($LASTEXITCODE -ne 0) { throw 'Windows executable packaging failed.' }
Copy-Item -LiteralPath (Join-Path $root 'README.md') -Destination (Join-Path $dist 'README.txt')
$zipPath = Join-Path $dist 'LibraCirculate-Windows-x64.zip'
Compress-Archive -LiteralPath (Join-Path $dist 'LibraCirculate'), (Join-Path $dist 'README.txt') -DestinationPath $zipPath -CompressionLevel Optimal
Write-Host "Built executable: $(Join-Path $dist 'LibraCirculate\LibraCirculate.exe')"
Write-Host "Portable download: $zipPath"
