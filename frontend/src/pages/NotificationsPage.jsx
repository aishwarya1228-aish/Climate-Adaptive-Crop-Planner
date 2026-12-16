import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client.js";
import { useI18n } from "../i18n/index.jsx";
import { Badge, Card, EmptyState, ErrorState, SkeletonBlock } from "../components/ui.jsx";

export default function NotificationsPage() {
  const { t } = useI18n();
  const [items, setItems] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      setItems(await api.get("/notifications?limit=100"));
    } catch (err) {
      setError(err.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function markRead(id) {
    try {
      await api.post(`/notifications/${id}/read`);
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="font-heading text-xl font-semibold text-forest">{t("notif.title")}</h1>
      </div>
      {error && <ErrorState message={error} onRetry={load} retryLabel={t("common.retry")} />}
      {items === null && !error && <Card><SkeletonBlock lines={4} /></Card>}
      {items?.length === 0 && <Card><EmptyState message={t("notif.empty")} /></Card>}
      {items?.length > 0 && (
        <ul className="space-y-3">
          {items.map((notification) => (
            <li key={notification.id}>
              <Card>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="font-medium text-forest">{notification.title}</p>
                    <p className="text-sm text-charcoal/80">{notification.body}</p>
                    <p className="text-xs text-charcoal/50 mt-1">{notification.created_at?.slice(0, 16)} · {notification.kind}</p>
                  </div>
                  {notification.is_read ? (
                    <Badge tone="stone">read</Badge>
                  ) : (
                    <button type="button" onClick={() => markRead(notification.id)}
                      className="text-xs underline text-forest">{t("notif.markRead")}</button>
                  )}
                </div>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
