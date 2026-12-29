# Jeu de la vie de Conway dont la premiere generation est MEDOUNE.
# Fichier volontairement en ASCII : PowerShell 5.1 lit les fichiers sans BOM en ANSI.
# Usage : vie           -> en boucle, une touche pour quitter
#         vie -Fois 1   -> une seule boucle
function vie {
    param([int]$Fois = 0)

    $cols = 61; $lignes = 18; $generations = 36
    if ([Console]::IsInputRedirected -and $Fois -lt 1) { $Fois = 1 }
    if ($Host.UI.RawUI.WindowSize.Width -lt $cols + 4 -or $Host.UI.RawUI.WindowSize.Height -lt 13) {
        Write-Host "[ERROR] Fenetre trop petite : il faut au moins $($cols + 4) colonnes et 13 lignes." -ForegroundColor Red
        return
    }

    $nom = @(
        '10001 11111 11110 01110 10001 10001 11111'
        '11011 10000 10001 10001 10001 11001 10000'
        '10101 10000 10001 10001 10001 10101 10000'
        '10101 11110 10001 10001 10001 10011 11110'
        '10001 10000 10001 10001 10001 10001 10000'
        '10001 10000 10001 10001 10001 10001 10000'
        '10001 11111 11110 01110 01110 10001 11111'
    )
    # Une cellule = un entier (y * $pas + x) ; la marge evite les debordements de ligne
    $pas = $cols + 2
    $dx = [math]::Floor(($cols - $nom[0].Length) / 2); $dy = [math]::Floor(($lignes - 7) / 2)
    $graine = @{}
    for ($y = 0; $y -lt 7; $y++) {
        for ($x = 0; $x -lt $nom[$y].Length; $x++) {
            if ($nom[$y][$x] -eq '1') { $graine[[int](($y + $dy) * $pas + $x + $dx)] = $true }
        }
    }

    $e = [char]27; $haut = [char]0x2580; $bas = [char]0x2584; $point = [char]0x00B7
    # Degrade violet -> bleu ; la version sombre garde le nom visible en filigrane
    $vif = @(); $sombre = @()
    $de = @(200, 80, 216); $vers = @(54, 188, 247)
    for ($x = 0; $x -lt $cols; $x++) {
        $rgb = 0..2 | ForEach-Object { $de[$_] + ($vers[$_] - $de[$_]) * $x / ($cols - 1) }
        $vif += ($rgb | ForEach-Object { [int]$_ }) -join ';'
        $sombre += ($rgb | ForEach-Object { [int]($_ * 0.2) }) -join ';'
    }

    # Images calculees au premier passage, puis rejouees
    $images = New-Object Collections.ArrayList
    $dessiner = {
        param($vivantes, $n)
        $sb = New-Object Text.StringBuilder
        for ($r = 0; $r -lt $lignes; $r += 2) {
            [void]$sb.Append('  ')
            for ($x = 0; $x -lt $cols; $x++) {
                $a = $r * $pas + $x; $b = $a + $pas
                $ca = if ($vivantes.ContainsKey($a)) { $vif[$x] } elseif ($graine.ContainsKey($a)) { $sombre[$x] } else { $null }
                $cb = if ($vivantes.ContainsKey($b)) { $vif[$x] } elseif ($graine.ContainsKey($b)) { $sombre[$x] } else { $null }
                if ($ca -and $cb) { [void]$sb.Append("$e[38;2;${ca}m$e[48;2;${cb}m$haut$e[0m") }
                elseif ($ca)      { [void]$sb.Append("$e[38;2;${ca}m$haut$e[0m") }
                elseif ($cb)      { [void]$sb.Append("$e[38;2;${cb}m$bas$e[0m") }
                else              { [void]$sb.Append(' ') }
            }
            [void]$sb.Append("`n")
        }
        $info = 'gen {0:d2} {1} pop {2:d3}' -f $n, $point, $vivantes.Count
        [void]$sb.Append("  $e[38;2;139;148;158m$info$e[0m`n")
        $sb.ToString()
    }
    $suivante = {
        param($vivantes)
        $voisins = @{}
        foreach ($c in $vivantes.Keys) {
            foreach ($d in (-$pas - 1), (-$pas), (-$pas + 1), -1, 1, ($pas - 1), $pas, ($pas + 1)) { $voisins[$c + $d]++ }
        }
        $nouvelles = @{}
        foreach ($c in $voisins.Keys) {
            $v = $voisins[$c]
            if (($v -eq 3 -or ($v -eq 2 -and $vivantes.ContainsKey($c))) -and
                $c -ge 0 -and $c -lt $lignes * $pas -and $c % $pas -lt $cols) { $nouvelles[$c] = $true }
        }
        $nouvelles
    }

    $hauteur = $lignes / 2 + 1
    $etat = $graine
    $clavier = -not [Console]::IsInputRedirected
    $chrono = New-Object Diagnostics.Stopwatch
    # Aller, puis rembobinage jusqu'au nom
    $ordre = @(0..$generations) + @(($generations - 1)..1)
    $premiere = $true
    Write-Host "$e[?25l" -NoNewline
    try {
        for ($tour = 1; $Fois -lt 1 -or $tour -le $Fois; $tour++) {
            for ($k = 0; $k -lt $ordre.Count; $k++) {
                $chrono.Restart()
                $n = $ordre[$k]
                if ($n -ge $images.Count) {
                    if ($n) { $etat = & $suivante $etat }
                    [void]$images.Add((& $dessiner $etat $n))
                }
                $remonter = if ($premiere) { '' } else { "$e[${hauteur}A" }
                $premiere = $false
                Write-Host ($remonter + $images[$n]) -NoNewline
                $attente = if ($k -eq 0) { 2000 } elseif ($n -eq $generations) { 1000 } elseif ($k -gt $generations) { 30 } else { 160 }
                while ($chrono.ElapsedMilliseconds -lt $attente) {
                    if ($clavier -and [Console]::KeyAvailable) { [void][Console]::ReadKey($true); return }
                    Start-Sleep -Milliseconds 10
                }
            }
        }
        # Fin normale : on laisse le nom a l'ecran
        Write-Host ("$e[${hauteur}A" + $images[0]) -NoNewline
    } finally {
        Write-Host "$e[0m$e[?25h" -NoNewline
    }
}
