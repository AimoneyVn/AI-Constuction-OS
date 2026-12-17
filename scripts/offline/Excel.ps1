$ErrorActionPreference = 'Stop'
$api = 'http://127.0.0.1:8765/api'
$client = New-Object System.Net.WebClient
$client.Proxy = $null
$client.Encoding = [Text.Encoding]::UTF8
function Read-Json($address) {
    $client.DownloadString($address) | ConvertFrom-Json
}
function Write-TextCell($cell, $value) {
    $cell.NumberFormat = '@'
    $cell.Value2 = "'" + [string]$value
}
Write-Host 'Mở ConstructionOS.exe trước. Tạo hoặc nhập dự án trên web.'
$projects = @(Read-Json $api)
$projects | Format-Table id,name | Out-Host
$id = [int](Read-Host 'Nhập ID dự án')
if ($id -lt 1 -or $id -notin $projects.id) { throw 'Không tìm thấy dự án' }
$url = "$api/$id"
$p = Read-Json $url
if (!$p.recorded) { throw 'Thiếu phiên bản dữ liệu' }
$excel = New-Object -ComObject Excel.Application
$book = $excel.Workbooks.Add(-4167)
$sheet = $book.Worksheets.Item(1)
$sheet.Name = "Ho so $id"
$excel.Visible = $true
$fields = 'name','building','section','contractor','package'
$labels = 'Dự án','Công trình','Hạng mục','Nhà thầu','Gói việc'
for ($i=0; $i -lt 5; $i++) {
    Write-TextCell $sheet.Cells.Item(($i+1),1) $labels[$i]
    Write-TextCell $sheet.Cells.Item(($i+1),2) $p.($fields[$i])
}
$sheet.Range('B1:B5').Locked = $false
$sheet.Range('B1:B5').Interior.Color = 13434879
$sheet.Range('A6').Value2 = 'BẢN NHÁP'
$sheet.Range('B6').Value2 = 'Sửa ô vàng hoặc chọn dòng bên dưới rồi trở về cửa sổ Excel.cmd'
$headers = 'Mã','Công việc','Đơn vị','KL hợp đồng','Đơn giá'
for ($i=0; $i -lt 5; $i++) { Write-TextCell $sheet.Cells.Item(7,($i+1)) $headers[$i] }
$r = 8
foreach ($item in $p.rows) {
    $c = 1
    foreach ($field in 'code','description','unit','quantity','unit_price') {
        Write-TextCell $sheet.Cells.Item($r,$c) $item.$field
        $c++
    }
    $r++
}
$sheet.Range('A:E').ColumnWidth = 21
$sheet.Columns.Item('B').ColumnWidth = 68
$sheet.Range('A7:E7').Interior.Color = 6571310
$sheet.Range('A7:E7').Font.Color = 16777215
$sheet.Range("A1:E$($r-1)").WrapText = $true
$sheet.UsedRange.Rows.AutoFit() | Out-Null
$sheet.Protect()
$excel.ActiveWindow.SplitRow = 7
$excel.ActiveWindow.FreezePanes = $true
while ($true) {
    $action = Read-Host 'L lưu ô vàng | X xem PDF | B xuất biên bản và phiếu theo dòng chọn | Q thoát'
    if ($action -eq 'Q') { break }
    try {
        if ($action -eq 'L') {
            $body = @{expected_version=$p.recorded}
            for ($i=0; $i -lt 5; $i++) {
                $cell = $sheet.Cells.Item(($i+1),2)
                if ($cell.HasFormula) { throw 'Không chấp nhận công thức' }
                $body[$fields[$i]] = [string]$cell.Value2
            }
            $client.Headers['Content-Type'] = 'application/json'
            $p = $client.UploadString("$url/profile",'POST',($body | ConvertTo-Json -Compress)) | ConvertFrom-Json
            Write-Host "Đã lưu phiên bản $($p.recorded)"
        } elseif ($action -in 'X','B') {
            $sel = $excel.Selection
            if ($sel.Worksheet.Parent.Name -ne $book.Name -or $sel.Worksheet.Name -ne $sheet.Name) {
                throw 'Chọn đúng trang dự án'
            }
            $indices = foreach ($area in $sel.Areas) {
                $first = $area.Row
                $last = $first + $area.Rows.Count - 1
                if ($first -lt 8 -or $last -ge $r) { throw 'Chỉ chọn các dòng BOQ' }
                $first..$last
            }
            $out = Join-Path ([Environment]::GetFolderPath('MyDocuments')) ("DuThao-$id-" + [guid]::NewGuid())
            New-Item -ItemType Directory -Path $out | Out-Null
            Write-Host $out
            $version = [uri]::EscapeDataString($p.recorded)
            foreach ($n in ($indices | Sort-Object -Unique)) {
                $code = [uri]::EscapeDataString($p.rows[$n-8].code)
                foreach ($form in 'minutes.pdf','minutes.docx','request.pdf','request.docx') {
                    $file = Join-Path $out "$n-$form"
                    $client.DownloadFile("$url/draft/${form}?code=$code&version=$version",$file)
                    if ($action -eq 'X') { Start-Process -FilePath $file; break }
                }
                if ($action -eq 'X') { break }
            }
            if ($action -eq 'B') { Invoke-Item $out }
        }
    } catch {
        Write-Warning $_.Exception.Message
        Write-Host 'Nếu lỗi 409, giữ bản đang sửa để đối chiếu và mở lại Excel.cmd. Kiểm tra tệp đã tải trước khi dùng.'
    }
}
