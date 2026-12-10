Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$outFile = "C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site\_new_token.txt"

$form = New-Object System.Windows.Forms.Form
$form.Text = "Yinuo System - GitHub Token (final step)"
$form.Size = New-Object System.Drawing.Size(700, 430)
$form.StartPosition = 'CenterScreen'

$instr = New-Object System.Windows.Forms.Label
$instr.Location = New-Object System.Drawing.Point(20, 15)
$instr.Size = New-Object System.Drawing.Size(660, 140)
$instr.Font = New-Object System.Drawing.Font('Microsoft YaHei', 10)
$instr.Text = "Local demo is 100% ready (tomorrow 9am is safe).`n`nOnly one step left: push the security patch to the Railway production site.`nThe old GitHub token is dead (401) - need a new one.`n`nHow to get it (2 min):`n1. Open https://github.com/settings/tokens`n2. Generate new token -> Classic`n3. Check `repo` -> Generate -> copy the ghp_... string"

$lbl = New-Object System.Windows.Forms.Label
$lbl.Text = "Paste new token (starts with ghp_):"
$lbl.Location = New-Object System.Drawing.Point(20, 160)
$lbl.AutoSize = $true

$box = New-Object System.Windows.Forms.TextBox
$box.Location = New-Object System.Drawing.Point(20, 185)
$box.Size = New-Object System.Drawing.Size(640, 28)
$box.Font = New-Object System.Drawing.Font('Consolas', 11)

$note = New-Object System.Windows.Forms.Label
$note.Text = "Click OK to save & close. Click SKIP to postpone - demo is NOT affected."
$note.Location = New-Object System.Drawing.Point(20, 222)
$note.AutoSize = $true

$btnOk = New-Object System.Windows.Forms.Button
$btnOk.Text = "OK"
$btnOk.Location = New-Object System.Drawing.Point(480, 260)
$btnOk.Size = New-Object System.Drawing.Size(90, 36)
$btnOk.Font = New-Object System.Drawing.Font('Microsoft YaHei', 11)
$btnOk.Add_Click({
    $t = $box.Text.Trim()
    if ($t -match '^ghp_' -or $t.Length -gt 30) {
        [System.IO.File]::WriteAllText($outFile, $t, (New-Object System.Text.UTF8Encoding($false)))
        [System.Windows.Forms.MessageBox]::Show("Saved. Auto-deploying now...", "OK")
    } else {
        [System.Windows.Forms.MessageBox]::Show("Token looks wrong (should start with ghp_) - please re-paste", "Error")
        return
    }
    $form.Close()
})

$btnSkip = New-Object System.Windows.Forms.Button
$btnSkip.Text = "SKIP"
$btnSkip.Location = New-Object System.Drawing.Point(585, 260)
$btnSkip.Size = New-Object System.Drawing.Size(90, 36)
$btnSkip.Add_Click({
    [System.IO.File]::WriteAllText($outFile, "SKIP", (New-Object System.Text.UTF8Encoding($false)))
    $form.Close()
})

$form.Controls.Add($instr)
$form.Controls.Add($lbl)
$form.Controls.Add($box)
$form.Controls.Add($note)
$form.Controls.Add($btnOk)
$form.Controls.Add($btnSkip)
[void]$form.ShowDialog()
