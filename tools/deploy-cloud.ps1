# Cloudflare Pages 一键部署脚本（Windows PowerShell）
# 前置条件：已执行过 `wrangler login` 或设置了 CLOUDFLARE_API_TOKEN + CLOUDFLARE_ACCOUNT_ID
# 用法：powershell -ExecutionPolicy Bypass -File tools/deploy-cloud.ps1 [-ProjectName blog8] [-Branch main]
param(
	[string]$ProjectName = "blog8",
	[string]$Branch = "main"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "==> [1/3] 检查 Cloudflare 登录状态"
$whoami = & cmd /c ".\node_modules\.bin\wrangler.cmd whoami 2>&1" | Out-String
if ($whoami -match "not authenticated") {
	Write-Host $whoami
	throw "Cloudflare 未登录：请先运行 .\node_modules\.bin\wrangler.cmd login，或设置 CLOUDFLARE_API_TOKEN / CLOUDFLARE_ACCOUNT_ID"
}

Write-Host "==> [2/3] 构建主站 + 知识库到 dist/"
& cmd /c "npx --yes pnpm@12.23.0 run build:cloud"
if ($LASTEXITCODE -ne 0) { throw "构建失败" }

Write-Host "==> [3/3] 上传 dist/ 到 Cloudflare Pages 项目 $ProjectName"
& cmd /c ".\node_modules\.bin\wrangler.cmd pages deploy dist --project-name $ProjectName --branch $Branch"
if ($LASTEXITCODE -ne 0) { throw "部署失败" }
Write-Host "完成：https://$ProjectName.pages.dev"
