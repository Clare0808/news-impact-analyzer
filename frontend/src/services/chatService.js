export async function askFinSight(payload) {
  let response;
  try {
    response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error('目前無法連線到 FinSight 後端，請確認後端服務已啟動。');
  }

  if (!response.ok) {
    const responseText = await response.text().catch(() => '');
    let body;
    try {
      body = JSON.parse(responseText);
    } catch {
      body = null;
    }

    if (body?.detail) throw new Error(body.detail);
    if (/ECONNREFUSED|ECONNRESET|proxy error/i.test(responseText)) {
      throw new Error('目前無法連線到 FinSight 後端，請確認後端服務已啟動。');
    }
    if (response.status >= 500) {
      throw new Error(`FinSight 後端發生錯誤（HTTP ${response.status}），請查看後端錯誤紀錄。`);
    }
    throw new Error(`FinSight 請求失敗（HTTP ${response.status}）。`);
  }
  return response.json();
}
