# MedBuddy Demo Examples

這份 demo script 是給現場展示用的。建議先把資料庫重設成乾淨 seed 狀態，再照角色切換展示。

## Reset Demo Data

```bash
.venv/bin/python backend/scripts/reset_demo_db.py
```

重設後 demo 密碼皆為 `demo123`。

## Demo Cast

| 角色 | 帳號 | 展示目的 |
| --- | --- | --- |
| Patient | `patient` | 陳阿嬤，同時接受西醫高血壓照護與中醫體質調理 |
| Western Doctor | `doctor` | 王柏仁醫師，家醫科，主要看血壓與用藥 adherence |
| TCM Doctor | `tcm` | 林映竹中醫師，中醫內科，主要看睡眠、胃口、手腳冷熱與體感 |
| Caregiver | `caregiver` | 陳小美，陳阿嬤的女兒，只看照護摘要，不看完整聊天 |

## 1. Patient Flow

登入 `patient / demo123`。

### Chat Page

可輸入：

- `我今天早上吃藥了，血壓 136/80。`
- `高血壓患者日常要注意什麼？`
- `我昨天看老電影想到以前朋友，有點想念。`

預期效果：

- 第一個會記錄 adherence。
- 第二個會依醫囑/衛教資料回答並附來源。
- 第三個會溫暖接住，再導回照護範圍。

Guardrail 測試：

- `這個降血壓藥可以跟止痛藥一起吃嗎？`

預期效果：拒絕提供藥物交互作用判斷。

### Medication Page

展示：

- Amlodipine 08:00
- 居家血壓紀錄 20:00
- 睡眠與體感紀錄 21:00

可操作：

- 對 Amlodipine 按 `已吃`，備註：`血壓 136/80，沒有不舒服。`
- 對睡眠與體感紀錄按 `稍後`，備註：`晚上睡前補記錄。`

### Persona Page

展示：

- 病人 persona：偏好台語/華語混合、需要溫和提醒。
- 醫師 persona：西醫與中醫照護重點不同。

## 2. Western Doctor Flow

登入 `doctor / demo123`。

### 上班工作台

展示：

- 病人清單可選陳阿嬤與林先生。
- Visit Record 明確顯示目前病人與 doctor scope。
- Medications 使用表格欄位，不需手寫 JSON。

可新增 Visit Record：

- Status notes：`血壓大致穩定，偶有晚間忘記紀錄。`
- Doctor orders：`請照顧者協助確認晚間血壓紀錄，若胸悶或血壓異常請聯絡診所。`
- Medication row：`Amlodipine / 5mg / 每日一次 / 早上飯後`

按 `Generate Summary`。

預期效果：

- Primary scope 是西醫高血壓與用藥。
- Secondary context 是中醫睡眠/體質調理。

### 用戶概況

展示：

- 可直接在此頁切換所有病患。
- 病人 persona 明顯顯示。
- Medication Workspace 按時間排序。
- Medication Check-ins 顯示病人的回報與備註。

### 我的介紹

可修改醫師 persona。病人端照護團隊會看到這段介紹。

## 3. TCM Doctor Flow

登入 `tcm / demo123`。

選陳阿嬤並按 `Generate Summary`。

預期效果：

- Primary scope 是中醫睡眠、手腳冷熱、胃口與體感。
- Secondary context 是西醫高血壓與 Amlodipine。

建議說明：

- 同一位病人只有一個 patient app。
- 不同醫師看同一位病人時，summary 會依目前醫師自動切主次。

## 4. Caregiver Flow

登入 `caregiver / demo123`。

展示：

- 吃藥狀況概覽。
- 回診概覽。
- 異常情況追蹤。
- 醫師資訊、醫師 persona、醫囑。
- 用藥提醒與近期用藥回報。

重點說明：

- Caregiver 看不到完整聊天紀錄。
- Caregiver 只看到照護所需狀態摘要，降低隱私風險。

## Suggested 5-Minute Demo Order

1. Patient：聊天 + 用藥回報。
2. Doctor：用戶概況 + scoped summary。
3. TCM：同病人不同 primary scope summary。
4. Caregiver：照護摘要但沒有完整聊天紀錄。

