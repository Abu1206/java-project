# Libra Circulate

**Library Book Circulation & Fine Calculation System** is a Java terminal application for managing a small library catalogue and its loans.

## Run the Windows application

Download and extract `dist/LibraCirculate-Windows-x64.zip`, then double-click `LibraCirculate/LibraCirculate.exe` (or run it from PowerShell). The package contains its own Java runtime. You do not need to install Java.

The launcher opens a terminal menu. The first run creates six sample catalogue records; all later changes are saved automatically in `%USERPROFILE%\.libra-circulate\library-data.bin`.

## Features

- Browse and search a catalogue of books, journals, and theses.
- Add catalogue items and check items out to named borrowers.
- Return items, calculate and record the fine, and inspect active loans and circulation history.
- View live fine estimates and simulate a fine for a selected due date and return date.
- Save the catalogue and circulation records locally between runs.

## Object-oriented design

`LibraryItem` is an abstract base class for `Book`, `Journal`, and `Thesis`. Each subtype supplies its own loan period and fine policy. The shared `calculateFine` method calls subtype-specific grace periods, daily rates, and caps through dynamic dispatch. The circulation workflow stores all items as `LibraryItem` objects and calculates fines without branching on item type.

`Loan` records borrower, checkout date, due date, return date, and the assessed fine. `LibraryStore` loads and saves the catalogue and loan history in the user's home directory.

## Fine rules used in this project

| Item type | Loan period | Fine |
|---|---:|---|
| Book | 14 days | NGN 100 per day after 2 grace days, capped at NGN 5,000 |
| Journal | 7 days | NGN 150 per day, no grace period, capped at NGN 7,500 |
| Thesis | 30 days | NGN 250 per day after 7 grace days, capped at NGN 10,000 |

These are sample project rules and can be adjusted in the corresponding classes under `src/library/`.

## Build from source (Windows)

Install a JDK 17 or later and make `javac`, `jar`, and `jpackage` available. Then run:

```powershell
./build.ps1
```

The build creates a Windows application image with a bundled runtime in `dist/LibraCirculate/` and a portable ZIP in `dist/LibraCirculate-Windows-x64.zip`.

To compile and run from a terminal without packaging:

```powershell
$sources = Get-ChildItem src -Filter *.java -Recurse | ForEach-Object FullName
javac -encoding UTF-8 -d out $sources
java -cp out library.LibraryApp
```

## Menu

1. Catalogue
2. Search
3. Check out an item
4. Return an item
5. Active loans and current fine estimates
6. Circulation history
7. Add catalogue item
8. Fine calculator
9. Fine policy
0. Save and exit
