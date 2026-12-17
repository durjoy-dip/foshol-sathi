// Only display the API's public error fields, never a proxy's HTML response.
export async function apiError(response: Response, fallback: string, language: 'bn'|'en' = 'bn') {
  const retry = response.headers.get('Retry-After')?.trim();
  if (response.status === 429) {
    if (retry && /^\d+$/.test(retry) && Number.isSafeInteger(Number(retry))) {
      const seconds = Number(retry);
      if (language === 'en') {
        return `Shared request limit reached. Wait ${seconds} second${seconds === 1 ? '' : 's'} before retrying.`;
      }
      return `এখন সেবা ব্যস্ত। ${seconds.toLocaleString('bn-BD', {useGrouping:false})} সেকেন্ড পরে আবার চেষ্টা করুন।`;
    }
    if (language === 'en') return 'Shared request limit reached. Please retry shortly.';
    fallback = 'এখন সেবা ব্যস্ত। একটু পরে আবার চেষ্টা করুন।';
  }
  const body = await response.json().catch(() => null);
  const message = language === 'en' ? body?.error?.message ?? body?.error?.message_bn : body?.error?.message_bn;
  return typeof message === 'string' && message.trim() ? message.trim() : fallback;
}
