# scripts/dev.ps1 - Windows PowerShell dev helper.
# Usage: scripts\dev.ps1 up|down|logs|ps|reset|ollama|backend|worker|frontend|test

[CmdletBinding()]
param(
    [Parameter(Position=0)][string]$Command = "help",
    [Parameter(ValueFromRemainingArguments=$true)][string[]]$Rest
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir   = Split-Path -Parent $ScriptDir
$Compose   = Join-Path $RootDir "infrastructure\docker-compose.yml"

function Require([string]$Tool) {
    if (-not (Get-Command $Tool -ErrorAction SilentlyContinue)) {
        Write-Error "error: '$Tool' is not installed or not on PATH"
        exit 1
    }
}

Push-Location $RootDir
try {
    switch ($Command) {
        "up"     { Require docker; docker compose -f $Compose up -d @Rest }
        "down"   { Require docker; docker compose -f $Compose down @Rest }
        "logs"   { Require docker; docker compose -f $Compose logs -f @Rest }
        "ps"     { Require docker; docker compose -f $Compose ps }
        "reset"  { Require docker; docker compose -f $Compose down -v }
        "ollama" {
            Require docker
            docker compose -f $Compose --profile ollama-pull run ollama-pull
        }
        "backend" {
            Require uv
            Push-Location (Join-Path $RootDir "backend")
            uv run uvicorn app.main:app --reload --port 5000
        }
        "worker" {
            Require uv
            Push-Location (Join-Path $RootDir "backend")
            uv run dramatiq app.workers.broker -p 1 -t 1
        }
        "frontend" {
            Require pnpm
            Push-Location (Join-Path $RootDir "frontend")
            pnpm dev
        }
        "test" {
            Require uv
            Push-Location (Join-Path $RootDir "backend")
            uv run pytest -q
        }
        default {
            @"
MediaForge dev helper (PowerShell)

  scripts\dev.ps1 up        Start core infra (postgres, minio, redis, mailhog)
  scripts\dev.ps1 down      Stop core infra
  scripts\dev.ps1 logs      Tail infra logs
  scripts\dev.ps1 ps        Show running infra containers
  scripts\dev.ps1 reset     Stop infra and delete volumes
  scripts\dev.ps1 ollama    Start Ollama and pull the default model
  scripts\dev.ps1 backend   Run the FastAPI dev server (uv)
  scripts\dev.ps1 worker    Run a Dramatiq worker (uv)
  scripts\dev.ps1 frontend  Run the Vite dev server (pnpm)
  scripts\dev.ps1 test      Run the backend test suite (pytest)
"@
        }
    }
} finally {
    Pop-Location
}