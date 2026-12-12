param(
    [Parameter(Mandatory=$true)][int]$Port,
    [string]$DatabaseName,
    [string]$DataRoot = 'data/phase4/power_bi/larger-001'
)
$ErrorActionPreference = 'Stop'
$pbiProcess = Get-Process PBIDesktop | Where-Object Path | Select-Object -First 1
$pbiBin = Split-Path -Parent $pbiProcess.Path
[Reflection.Assembly]::LoadFrom((Join-Path $pbiBin 'Microsoft.AnalysisServices.Server.Core.dll')) | Out-Null
[Reflection.Assembly]::LoadFrom((Join-Path $pbiBin 'Microsoft.AnalysisServices.Server.Tabular.dll')) | Out-Null
[Reflection.Assembly]::LoadFrom((Join-Path $pbiBin 'Microsoft.PowerBI.AdomdClient.dll')) | Out-Null
$server = New-Object Microsoft.AnalysisServices.Tabular.Server
$server.Connect("localhost:$Port")
if (-not $DatabaseName) { $DatabaseName = $server.Databases[0].Name }
$model = $server.Databases.FindByName($DatabaseName).Model
foreach ($measure in $model.Tables.Find('fact_sales_transactions').Measures) {
    if ($measure.State.ToString() -ne 'Ready') { throw "Measure is not ready: $($measure.Name): $($measure.State) $($measure.ErrorMessage)" }
}
$relations = @($model.Relationships | Select-Object @{n='from';e={$_.FromTable.Name + '.' + $_.FromColumn.Name}},@{n='to';e={$_.ToTable.Name + '.' + $_.ToColumn.Name}},IsActive,@{n='direction';e={$_.CrossFilteringBehavior.ToString()}})
if ($relations.Count -ne 4 -or @($relations | Where-Object { -not $_.IsActive -or $_.direction -ne 'OneDirection' }).Count) { throw 'Expected four active one-direction dimension relationships.' }
$server.Disconnect()
$reference = Get-Content -Raw -LiteralPath (Join-Path $DataRoot 'sql_checks.json') | ConvertFrom-Json
$mapping = [ordered]@{
    transaction_lines='Transaction Lines'; sales_value='Sales Value'; known_customers='Known Purchasing Customers';
    average_line_value='Average Value per Transaction Line'; unknown_article_lines='Unknown Article Lines';
    unknown_article_rate='Unknown Article Rate'; channel_share='Channel Share';
    repeat_customers='Customers Active on 2+ Dates'; repeat_customer_rate='Repeat Customer Rate';
    unknown_customer_lines='Unknown Customer Lines'
}
$countFields = @('transaction_lines','known_customers','unknown_article_lines','repeat_customers','unknown_customer_lines')
$ratioFields = @('unknown_article_rate','channel_share','repeat_customer_rate')
$connection = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port;Initial Catalog=$DatabaseName")
$connection.Open()
$results = @()
try {
    foreach ($case in $reference.cases) {
        $fields = @($mapping.GetEnumerator() | ForEach-Object { '"' + $_.Key + '", [' + $_.Value + ']' }) -join ', '
        $expression = 'ROW(' + $fields + ')'
        if ($case.dax_filter) { $expression = 'CALCULATETABLE(' + $expression + ', ' + $case.dax_filter + ')' }
        $command = $connection.CreateCommand()
        $command.CommandText = 'EVALUATE ' + $expression
        $reader = $command.ExecuteReader()
        if (-not $reader.Read()) { throw "No DAX result: $($case.case)" }
        for ($columnIndex=0; $columnIndex -lt $reader.FieldCount; $columnIndex++) {
            $name=$reader.GetName($columnIndex).Trim('[',']')
            $actual=$reader.GetValue($columnIndex)
            if ($actual -is [DBNull]) { $actual=$null }
            $expected=$case.values.$name
            $tolerance=if ($name -in $countFields) { 0 } elseif ($name -in $ratioFields) { 0.000001 } else { 0.0001 }
            $difference=if ($null -ne $expected -and $null -ne $actual) { [Math]::Abs([double]$expected-[double]$actual) } else { $null }
            $passed=if ($null -eq $expected) { $null -eq $actual } else { $null -ne $actual -and $difference -le $tolerance }
            $results += [PSCustomObject]@{Case=$case.case;Metric=$name;Publication=$reference.publication.run_id;Filters=($case.base_filter+'; '+$case.channel_filter);SQL=$expected;DAX=$actual;Difference=$difference;Tolerance=$tolerance;Status=if($passed){'PASSED'}else{'FAILED'}}
        }
        $reader.Close()
    }
    # Audit is publication-wide and is intentionally disconnected from sales slicers.
    $command=$connection.CreateCommand()
    $command.CommandText='EVALUATE ROW("Quarantined", [Quarantined Events], "Rate", [Quarantine Rate], "MissingDescription", [Catalog Missing Description Rate], "Published", [Published Release], "CompletionChecksum", SELECTEDVALUE(pipeline_audit[gold_completion_sha256]), "PublishedAt", SELECTEDVALUE(pipeline_audit[published_at_utc]))'
    $reader=$command.ExecuteReader()
    $reader.Read()|Out-Null
    $audit=@{}
    for ($i=0; $i -lt $reader.FieldCount; $i++) { $audit[$reader.GetName($i).Trim('[',']')]=$reader.GetValue($i) }
    $reader.Close()
    if ($audit.Quarantined -ne 1 -or [Math]::Abs([double]$audit.Rate-1/6) -gt 1e-12 -or [Math]::Abs([double]$audit.MissingDescription-1/3) -gt 1e-12 -or $audit.Published -ne 'larger-001') { throw 'Audit measures failed independent expectations.' }
    if ($audit.CompletionChecksum -ne $reference.publication.gold_completion_sha256 -or $audit.PublishedAt -ne $reference.publication.published_at) { throw 'Power BI and SQL reference different publication snapshots.' }
} finally { $connection.Close() }
$results | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $DataRoot 'power_bi_checks.json') -Encoding utf8
$results | Export-Csv -LiteralPath (Join-Path $DataRoot 'power_bi_checks.csv') -NoTypeInformation -Encoding utf8
$failed=@($results | Where-Object Status -eq 'FAILED')
[PSCustomObject]@{Comparisons=$results.Count;Passed=$results.Count-$failed.Count;Failed=$failed.Count;Audit=$audit;Relationships=$relations} | ConvertTo-Json -Depth 5
if ($failed.Count) { $failed | Format-Table -AutoSize; throw 'SQL/DAX comparisons failed.' }
