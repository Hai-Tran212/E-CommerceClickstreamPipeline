# Create a fresh checkout's ignored local credentials without displaying secrets.
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$envPath = Join-Path $projectRoot '.env'
if (Test-Path -LiteralPath $envPath) {
    throw '.env already exists. Keep its configured credentials; this helper never overwrites them.'
}
$template = [IO.File]::ReadAllText((Join-Path $projectRoot '.env.example'))
$generator = [Security.Cryptography.RandomNumberGenerator]::Create()
try {
    foreach ($key in @('POSTGRES_PASSWORD', 'WRITER_PASSWORD', 'EXTRACTOR_PASSWORD')) {
        $bytes = New-Object byte[] 32
        $generator.GetBytes($bytes)
        $secret = [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
        $template = [regex]::Replace($template, ('(?m)^' + $key + '=.*$'), ($key + '=' + $secret))
    }
} finally {
    $generator.Dispose()
}
[IO.File]::WriteAllText($envPath, $template, (New-Object Text.UTF8Encoding($false)))
'Created ignored .env with independent owner, writer, and extractor passwords. Values were not printed.'
