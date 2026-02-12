# **🚀 خطة دورة التطوير القادمة \- Super Browser v2.0**

## **Next Development Cycle Plan (Revised)**

**الإصدار:** 2.0-RC1 (Ready-to-Code)  
 **تاريخ التحديث:** 2026-01-27

---

## **⚠️ تنبيه هام: علاقة هذه الخطة بالوثائق السابقة**

**هذه خطة v2.0 Development Cycle مستقلة تمامًا عن v1.1 Master Documentation.**

الـ Milestones M0-M4 في Master Documentation v1.1 تشير إلى مراحل **مكتملة سابقًا** (Backend CLI-first).

الـ Milestones M1-M5 في هذه الخطة تشير إلى مراحل **الدورة الجديدة** (GUI \+ Cloud Sync).

### **جدول Mapping للمراجع**

| Master Doc v1.1 | الحالة | خطة v2.0 | الوصف |
| ----- | ----- | ----- | ----- |
| M0 (Foundation) | ✅ Done | \- | FastAPI skeleton |
| M1 (Profile CRUD) | ✅ Done | \- | Backend CRUD |
| M2 (Sessions) | ✅ Done | \- | Cookies, Bookmarks |
| M3 (Anti-Detect) | ✅ Done | \- | JS injection |
| M4 (Native) | 🚧 Placeholder | \- | NativeShim/OSHelper |
| \- | **جديد** | **v2-M1** | Foundation & Infrastructure |
| \- | **جديد** | **v2-M2** | Profile Management GUI |
| \- | **جديد** | **v2-M3** | Advanced GUI Features |
| \- | **جديد** | **v2-M4** | Cloud Sync MVP |
| \- | **جديد** | **v2-M5** | E2E & Observability |

---

## **🔧 التصحيحات المُطبَّقة**

| \# | المشكلة | التصحيح |
| ----- | ----- | ----- |
| A | "httpx wrapper" في GUI خطأ | ✅ تم التصحيح: **axios \+ React Query** |
| B | تعارض ترقيم Milestones | ✅ تم التوضيح: v2-M1..M5 منفصلة |
| C | Audit Writes بدون migration | ✅ تمت إضافة Story S1.2.2a |
| D | E2E Framework غير محدد | ✅ تم التحديد: **Playwright \+ Electron** |
| E | MongoDB Gate مفتوح | ✅ تم الإغلاق: **MongoDB (قرار نهائي)** |
| F | Email Service غير محدد | ✅ تم التحديد: **Password Reset \= Deferred** |

---

## **🧪 Test Infrastructure (إضافة توثيقية)**

### **GUI Test Stack**

| الطبقة | الأداة | الاستخدام |
| ----- | ----- | ----- |
| Unit Tests | **Vitest** \+ **React Testing Library** | Component tests |
| Integration | **Vitest** \+ **MSW** (Mock Service Worker) | API mocking |
| E2E | **Playwright** (Electron mode) | Full flow tests |

### **Backend Test Stack**

| الطبقة | الأداة | الاستخدام |
| ----- | ----- | ----- |
| Unit Tests | **pytest** | Function/class tests |
| Integration | **pytest** \+ **httpx.AsyncClient** | API tests |
| E2E | **pytest** \+ **Playwright** | Browser automation |

### **بيئة تشغيل E2E**

| البيئة | الاستخدام | الملاحظات |
| ----- | ----- | ----- |
| **Local (Dev)** | Windows 10/11 | Playwright \+ Electron locally |
| **CI (GitHub Actions)** | `windows-latest` | Self-hosted runner للـ privileged tests |

### **Test Data Fixtures**

```
tests/
├── fixtures/
│   ├── seed_profiles.json      # 5 test profiles
│   ├── seed_proxies.json       # 10 test proxies
│   ├── seed_extensions.json    # 2 test packs
│   └── seed_bookmarks.json     # 20 test bookmarks
├── conftest.py                 # Pytest fixtures
└── setup_test_db.py           # DB seeding script
```

**قاعدة:** كل milestone test يبدأ بـ `setup_test_db.py` لضمان deterministic results.

---

## **🔒 Owner Approval Gates (مُحدَّثة)**

| القرار | الحالة | القيمة النهائية |
| ----- | ----- | ----- |
| MongoDB vs Supabase | ✅ **مُغلق** | **MongoDB** (أساسي) |
| Server Hosting | ⏳ مفتوح | سيرفر منفصل (يُحدد لاحقًا) |
| Email Service | ✅ **مُغلق** | **Deferred** (لا password reset في MVP) |
| File Storage | ⏳ مفتوح | S3/MinIO (يُحدد مع Server Hosting) |

---

# **📍 Milestone v2-M1: Foundation & Infrastructure (مُصحَّح)**

## **المدة: 2-3 أسابيع**

### **📚 Epic 1.2: Core Backend Fixes (مُصحَّح)**

| Story ID | العنوان | الوصف | AC | Dependencies | Files Affected |
| ----- | ----- | ----- | ----- | ----- | ----- |
| **S1.2.2a** | **Audit Table Migration** | **التأكد من وجود جدول audit\_events وتشغيل migration** | ✓ Migration 0010 يعمل ✓ `SELECT * FROM audit_events` لا يرجع error | \- | `src/db/migrations/0010_create_audit_events.sql` |
| S1.2.2b | Audit Writes Wiring | ربط INSERT لـ audit\_events | ✓ كل profile start/stop يُسجل ✓ `/audit` يرجع بيانات | **S1.2.2a** | `src/logging/logger.py`, `src/db/audit_repository.py` |

### **📚 Epic 1.3: Electron Shell Setup (مُصحَّح)**

| Story ID | العنوان | الوصف | AC | Dependencies | Files Affected |
| ----- | ----- | ----- | ----- | ----- | ----- |
| S1.3.1 | Electron \+ Vite \+ React | إعداد المشروع الأساسي | ✓ `npm run dev` يفتح نافذة ✓ Hot reload يعمل | \- | `gui/package.json`, `gui/electron/`, `gui/src/` |
| S1.3.2 | TypeScript Config | إعداد tsconfig \+ paths | ✓ No TS errors ✓ Path aliases تعمل | S1.3.1 | `gui/tsconfig.json` |
| S1.3.3 | Tailwind \+ UI Library | إعداد Tailwind \+ shadcn/ui | ✓ Components تعمل | S1.3.1 | `gui/tailwind.config.js`, `gui/src/components/ui/` |
| **S1.3.4** | **API Client Setup** | **إعداد React Query \+ axios** | ✓ Health endpoint يُستدعى ✓ Error handling موحد | S1.3.1 | `gui/src/lib/api.ts`, `gui/src/lib/axios.ts` |
| S1.3.5 | Dashboard Shell | شاشة Dashboard أولية (stats فقط) | ✓ يعرض عدد Profiles ✓ يعرض Running count | S1.3.4 | `gui/src/pages/Dashboard.tsx` |
| **S1.3.6** | **Test Infrastructure Setup** | **إعداد Vitest \+ RTL \+ Playwright** | ✓ `npm run test` يعمل ✓ `npm run test:e2e` يعمل | S1.3.1 | `gui/vitest.config.ts`, `gui/playwright.config.ts` |

### **التفاصيل التقنية لـ S1.3.4 (API Client)**

typescript

```ts
// gui/src/lib/axios.ts
import axios from 'axios';

export const api = axios.create({
  baseURL: 'http://127.0.0.1:8000/api/v1',
  headers: {
    'X-Local-Token': import.meta.env.VITE_API_TOKEN || 'local-token-placeholder',
  },
});

// gui/src/lib/api.ts
import { QueryClient } from '@tanstack/react-query';
import { api } from './axios';

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

// Example hook
export const useProfiles = () => {
  return useQuery({
    queryKey: ['profiles'],
    queryFn: () => api.get('/profiles').then(res => res.data),
  });
};
```

### **التفاصيل التقنية لـ S1.3.6 (Test Infrastructure)**

typescript

```ts
// gui/vitest.config.ts
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.test.{ts,tsx}'],
  },
});

// gui/playwright.config.ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  use: {
    // Electron mode
    launchOptions: {
      executablePath: require('electron'),
      args: ['.'],
    },
  },
});
```

---

# **📍 Milestone v2-M4: Cloud Sync MVP (مُصحَّح)**

## **المدة: 4-5 أسابيع**

### **📚 Epic 4.2: Authentication (مُصحَّح)**

| Story ID | العنوان | الوصف | AC | Dependencies | Files Affected |
| ----- | ----- | ----- | ----- | ----- | ----- |
| S4.2.1 | User Registration | تسجيل مستخدم جديد | ✓ Email \+ Password ✓ Email validation (format only) ✓ Password hashing (bcrypt) | S4.1.2 | `server/routes/auth.py` |
| S4.2.2 | User Login | تسجيل الدخول | ✓ Returns JWT tokens ✓ Access \+ Refresh tokens | S4.2.1 | `server/routes/auth.py` |
| S4.2.3 | Token Refresh | تجديد الـ token | ✓ Refresh token → new access token | S4.2.2 | `server/routes/auth.py` |
| S4.2.4 | Password Reset | إعادة تعيين كلمة المرور | **⏸️ DEFERRED** \- خارج MVP | \- | \- |

**ملاحظة:** Password Reset مؤجل للدورة التالية. في MVP، لو المستخدم نسي كلمة المرور، يتواصل مع الدعم يدوياً.

### **📚 Epic 4.1: Sync Server Setup (مُصحَّح \- MongoDB نهائي)**

| Story ID | العنوان | الوصف | AC | Dependencies | Files Affected |
| ----- | ----- | ----- | ----- | ----- | ----- |
| S4.1.1 | Server Project Setup | إنشاء مشروع server منفصل | ✓ FastAPI \+ **MongoDB** (motor async driver) ✓ Docker compose | \- | `server/`, `docker-compose.yml` |
| S4.1.2 | MongoDB Collections | تصميم الـ collections | ✓ `users`, `devices`, `sync_profiles`, `sync_artifacts`, `sync_log` | S4.1.1 | `server/models/` |

### **MongoDB Schema (تفصيل)**

javascript

```javascript
// users collection
{
  _id: ObjectId,
  email: String (unique, indexed),
  password_hash: String,
  created_at: DateTime,
  updated_at: DateTime
}

// devices collection
{
  _id: ObjectId,
  user_id: ObjectId (indexed),
  device_name: String,
  device_id: String (unique per user),
  last_sync_at: DateTime,
  created_at: DateTime,
  revoked: Boolean
}

// sync_profiles collection
{
  _id: ObjectId,
  user_id: ObjectId (indexed),
  local_id: String,  // Profile ID from client
  data: Object,      // Full profile config
  version: Number,   // For conflict detection
  updated_at: DateTime,
  deleted: Boolean
}

// sync_artifacts collection
{
  _id: ObjectId,
  user_id: ObjectId (indexed),
  artifact_type: String,  // "bookmarks", "proxies", "extensions", "audit"
  local_id: String,
  data: Object,
  version: Number,
  updated_at: DateTime,
  deleted: Boolean
}

// sync_files collection (GridFS metadata)
{
  _id: ObjectId,
  user_id: ObjectId,
  artifact_type: String,  // "cookies", "storage_state", "session_export"
  local_id: String,
  file_id: ObjectId,      // GridFS file reference
  checksum: String,
  version: Number,
  uploaded_at: DateTime
}
```

---

# **📄 ملف package.json للـ GUI (مرجع)**

json

```json
{
  "name": "super-browser-gui",
  "version": "2.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "test": "vitest",
    "test:ui": "vitest --ui",
    "test:e2e": "playwright test",
    "lint": "eslint src --ext ts,tsx",
    "electron:dev": "concurrently \"vite\" \"electron .\"",
    "electron:build": "vite build && electron-builder"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0",
    "@tanstack/react-query": "^5.0.0",
    "axios": "^1.6.0",
    "zustand": "^4.4.0",
    "tailwindcss": "^3.4.0",
    "framer-motion": "^10.16.0",
    "recharts": "^2.10.0",
    "react-hook-form": "^7.48.0",
    "zod": "^3.22.0",
    "i18next": "^23.7.0",
    "react-i18next": "^13.5.0",
    "lucide-react": "^0.300.0",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.0.0",
    "tailwind-merge": "^2.0.0"
  },
  "devDependencies": {
    "typescript": "^5.3.0",
    "vite": "^5.0.0",
    "electron": "^28.0.0",
    "electron-builder": "^24.9.0",
    "concurrently": "^8.2.0",
    "@vitejs/plugin-react": "^4.2.0",
    "vitest": "^1.0.0",
    "@testing-library/react": "^14.1.0",
    "@testing-library/jest-dom": "^6.1.0",
    "jsdom": "^23.0.0",
    "@playwright/test": "^1.40.0",
    "msw": "^2.0.0",
    "eslint": "^8.55.0",
    "@typescript-eslint/eslint-plugin": "^6.13.0",
    "@typescript-eslint/parser": "^6.13.0",
    "autoprefixer": "^10.4.16",
    "postcss": "^8.4.32"
  }
}
```

---

# **📄 ملف requirements.txt للـ Sync Server (مرجع)**

python

```py
# server/requirements.txt
# Super Browser Sync Server - Python 3.11+

# Core Framework
fastapi>=0.109.0,<1.0.0
uvicorn[standard]>=0.25.0,<1.0.0
pydantic>=2.5.0,<3.0.0
pydantic-settings>=2.1.0,<3.0.0

# MongoDB
motor>=3.3.0,<4.0.0           # Async MongoDB driver
pymongo>=4.6.0,<5.0.0         # Sync operations if needed

# Authentication
python-jose[cryptography]>=3.3.0,<4.0.0  # JWT
passlib[bcrypt]>=1.7.4,<2.0.0            # Password hashing
python-multipart>=0.0.6,<1.0.0           # Form data

# Async utilities
anyio>=4.0.0,<5.0.0
httpx>=0.26.0,<1.0.0

# Logging
structlog>=24.1.0,<25.0.0

# Testing
pytest>=7.4.0,<9.0.0
pytest-asyncio>=0.23.0,<1.0.0
pytest-cov>=4.1.0,<6.0.0

# Dev tools
ruff>=0.1.0,<1.0.0
mypy>=1.8.0,<2.0.0
```

---

# **🧪 Test Fixtures Structure**

python

````py
# tests/fixtures/seed_profiles.json
[
  {
    "id": "test-profile-001",
    "name": "Test Marketing Profile",
    "group_name": "marketing",
    "tags": ["facebook", "ads"],
    "config_json": {"userAgent": "Mozilla/5.0..."}
  },
  {
    "id": "test-profile-002",
    "name": "Test QA Profile",
    "group_name": "qa",
    "tags": ["testing"],
    "config_json": {}
  }
  // ... 3 more
]

# tests/fixtures/seed_proxies.json
[
  {
    "id": "test-proxy-001",
    "name": "US Proxy 1",
    "type": "http",
    "host": "proxy.example.com",
    "port": 8080,
    "group_name": "us-proxies"
  }
  // ... 9 more
]

# tests/conftest.py
import pytest
import json
from pathlib import Path

@pytest.fixture(scope="session")
def seed_profiles():
    path = Path(__file__).parent / "fixtures" / "seed_profiles.json"
    return json.loads(path.read_text())

@pytest.fixture(scope="function")
async def seeded_db(seed_profiles):
    """Seed database before each test, cleanup after."""
    # Insert seed data
    for profile in seed_profiles:
        await ProfileRepository.create(**profile)
    yield
    # Cleanup
    await ProfileRepository.delete_all_test_profiles()
```

---

# ✅ ملخص التصحيحات

| # | المشكلة | الحالة | التصحيح |
|---|---------|--------|---------|
| A | httpx في GUI | ✅ مُصحَّح | `axios` + React Query |
| B | ترقيم Milestones | ✅ مُصحَّح | v2-M1..M5 + Mapping table |
| C | Audit Table | ✅ مُصحَّح | Story S1.2.2a مضاف |
| D | E2E Framework | ✅ مُصحَّح | Playwright Electron + Vitest |
| E | MongoDB Gate | ✅ مُغلق | MongoDB نهائي |
| F | Email Service | ✅ مُغلق | Password Reset = Deferred |
| + | Test Runners | ✅ موثق | Vitest + RTL + Playwright |
| + | E2E Environment | ✅ موثق | Local + Windows CI |
| + | Test Fixtures | ✅ موثق | JSON seeds + conftest.py |

---

# 📊 الخطة الآن Ready-to-Code ✅
```
┌─────────────────────────────────────────────────────────────────────┐
│             Super Browser v2.0 Roadmap (READY-TO-CODE)             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  v2-M1: Foundation       ███████░░░░░░░░░░░░░░░░░░░░░░  2-3 weeks  │
│  v2-M2: Profile GUI      ░░░░░░░███████████░░░░░░░░░░░░  3-4 weeks  │
│  v2-M3: Advanced GUI     ░░░░░░░░░░░░░░░░░░█████████░░░  3-4 weeks  │
│  v2-M4: Cloud Sync       ░░░░░░░░░░░░░░░░░░░░░░░░░░████  4-5 weeks  │
│  v2-M5: E2E & Polish     ░░░░░░░░░░░░░░░░░░░░░░░░░░░░██  2-3 weeks  │
│                                                                     │
│  ✅ All 6 issues FIXED                                              │
│  ✅ Test infrastructure DOCUMENTED                                  │
│  ✅ Owner gates CLOSED (MongoDB, Email=Deferred)                    │
│  ✅ Milestone numbering CLARIFIED (v2-M1..M5)                       │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
````

