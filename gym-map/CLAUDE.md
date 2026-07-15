# RockChannel - クライミングジムマップ

## プロジェクト概要
rockchannel.jp のサブディレクトリ（/gym-map/）で動作するクライミングジム検索ポータル。
WordPress（本体）と独自バックエンド（ジムマップ）の二軸構成。

## 技術スタック
- **Frontend**: Next.js 14+ (App Router) + TypeScript (strict) + Tailwind CSS
- **Map**: Leaflet (Phase 1) → MapLibre GL JS (Phase 2)
- **Backend**: Node.js + Fastify
- **Database**: PostgreSQL 16 + PostGIS + Redis
- **Deploy**: Nginx リバースプロキシ（WordPress共存）
- **Payment**: Stripe Japan (Phase 2)

## コーディング規約
- TypeScript strict mode必須
- ESLint + Prettier
- コミットメッセージ: Conventional Commits
- コード内コメント: 英語
- .company/ 内ドキュメント: 日本語

## ディレクトリ構成
- `src/` — アプリケーションコード（将来）
- `.company/` — 組織管理ドキュメント
- `docs/` — 公開技術ドキュメント（将来）

## Claude Code スキル活用方針
- 新機能実装時: `tdd` → `verification-loop` → `security-review`
- API設計時: `api-design` → `backend-patterns`
- DB操作時: `postgres-patterns` → `database-migrations`
- コンテンツ制作時: `seo-blog-writer` or `seo-blog-writer-teams`
- 調査時: `deep-research` or `market-research`
- 並列作業時: `dispatching-parallel-agents` or `devfleet`
