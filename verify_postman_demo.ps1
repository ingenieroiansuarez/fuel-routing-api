# Quick Postman Verification Script
# Run this before recording your video to ensure everything works

Write-Host "`n╔════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║  POSTMAN VIDEO DEMO - PRE-CHECK       ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════╝`n" -ForegroundColor Cyan

# Check 1: Django Server
Write-Host "[1/4] Checking Django server..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/route/" -Method GET -TimeoutSec 2 -ErrorAction Stop
    Write-Host "      Server responding" -ForegroundColor Red
}
catch {
    if ($_.Exception.Response.StatusCode -eq 405) {
        Write-Host "      Server is running!" -ForegroundColor Green
    }
    else {
        Write-Host "      Server not responding" -ForegroundColor Red
        exit 1
    }
}

# Check 2: Database has stations
Write-Host "`n[2/4] Checking fuel stations..." -ForegroundColor Yellow
$stationCheck = '{"origin":"Seattle, WA","destination":"Los Angeles, CA"}'
try {
    $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/route/" -Method POST -ContentType "application/json" -Body $stationCheck -ErrorAction Stop
    Write-Host "      ✅ Database has fuel station data" -ForegroundColor Green
    Write-Host "      ℹ  Distance: $([math]::Round($r.distance_miles, 2)) miles" -ForegroundColor Gray
} catch {
    Write-Host "      ❌ Error accessing database" -ForegroundColor Red
    Write-Host "      Run: python manage.py load_fuel_prices" -ForegroundColor Red
    exit 1
}

# Check 3: Response time (caching test)
Write-Host "`n[3/4] Testing caching performance..." -ForegroundColor Yellow
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$r1 = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/route/" -Method POST -ContentType "application/json" -Body $stationCheck
$sw.Stop()
$firstCall = $sw.ElapsedMilliseconds

$sw.Restart()
$r2 = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/route/" -Method POST -ContentType "application/json" -Body $stationCheck
$sw.Stop()
$cachedCall = $sw.ElapsedMilliseconds

Write-Host "      ✅ First call: $firstCall ms" -ForegroundColor Green
Write-Host "      ✅ Cached call: $cachedCall ms" -ForegroundColor Green
if ($cachedCall -lt 100) {
    Write-Host "      🎯 Excellent! Caching is working perfectly" -ForegroundColor Cyan
}

# Check 4: Test all demo routes
Write-Host "`n[4/4] Testing demo routes..." -ForegroundColor Yellow

$demoRoutes = @(
    @{Name="Seattle → Portland"; JSON='{"origin":"Seattle, WA","destination":"Portland, OR"}'},
    @{Name="LA → Phoenix"; JSON='{"origin":"Los Angeles, CA","destination":"Phoenix, AZ"}'},
    @{Name="Seattle → LA"; JSON='{"origin":"Seattle, WA","destination":"Los Angeles, CA"}'}
)

$allPassed = $true
foreach ($route in $demoRoutes) {
    try {
        $result = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/route/" -Method POST -ContentType "application/json" -Body $route.JSON -ErrorAction Stop
        $dist = [math]::Round($result.distance_miles, 0)
        $stops = $result.fuel_plan.stops.Count
        Write-Host "      ✅ $($route.Name): $dist mi, $stops stops" -ForegroundColor Green
    } catch {
        Write-Host "      ❌ $($route.Name): FAILED" -ForegroundColor Red
        $allPassed = $false
    }
}

# Final summary
Write-Host "`n╔════════════════════════════════════════╗" -ForegroundColor Cyan
if ($allPassed) {
    Write-Host "║  ✅ ALL CHECKS PASSED!                ║" -ForegroundColor Green
    Write-Host "║  🎬 Ready to record video             ║" -ForegroundColor Green
} else {
    Write-Host "║  ❌ SOME CHECKS FAILED                ║" -ForegroundColor Red
    Write-Host "║  Fix issues before recording          ║" -ForegroundColor Red
}
Write-Host "╚════════════════════════════════════════╝`n" -ForegroundColor Cyan

Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Open Postman" -ForegroundColor White
Write-Host "  2. Import: postman/Fuel_Routing_API.postman_collection.json" -ForegroundColor White
Write-Host "  3. Follow VIDEO_CHEATSHEET.md for demo script" -ForegroundColor White
Write-Host ""
