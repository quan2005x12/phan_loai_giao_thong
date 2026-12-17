import { useEffect, useState } from 'react';
import { History, Trash2, Eye, RefreshCw } from 'lucide-react';
import {
  deleteHistoryRecord,
  fetchHistory,
  fetchHistoryDetail,
} from '../api/client';

export default function HistoryTab({ refreshSignal, onOpenRecord }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadHistory = () => {
    setLoading(true);
    fetchHistory(40)
      .then((res) => {
        setData(res);
        setError('');
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadHistory();
  }, [refreshSignal]);

  const handleDelete = async (id) => {
    try {
      await deleteHistoryRecord(id);
      loadHistory();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleView = async (id) => {
    try {
      const detail = await fetchHistoryDetail(id);
      if (onOpenRecord) onOpenRecord(detail);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="card">
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 8,
        }}
      >
        <div className="card-title" style={{ marginBottom: 0 }}>
          <History size={18} color="#38bdf8" />
          Lịch sử ảnh đã phân loại ({data?.total_records ?? 0})
        </div>
        <button className="btn btn-ghost" onClick={loadHistory}>
          <RefreshCw size={14} /> Làm mới
        </button>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {loading ? (
        <div style={{ padding: 36, textAlign: 'center', color: 'var(--text-muted)' }}>
          Đang tải lịch sử...
        </div>
      ) : data && data.items.length > 0 ? (
        <div className="history-grid">
          {data.items.map((item) => (
            <div className="history-card" key={item.id}>
              <img
                src={item.thumbnail_base64}
                alt={item.filename}
                className="history-thumb"
              />
              <div className="history-body">
                <div style={{ fontWeight: 600, fontSize: '0.9rem', wordBreak: 'break-all' }}>
                  {item.filename}
                </div>
                <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
                  {new Date(item.created_at).toLocaleString('vi-VN')} • {item.processing_time_ms} ms
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 2 }}>
                  <span className="badge badge-success">
                    {item.valid_vehicles}/{item.total_vehicles} phương tiện rõ
                  </span>
                  <span className="badge">
                    {item.mode_used === 'street' ? 'Đường phố' : 'Cận cảnh'}
                  </span>
                </div>
                <div
                  style={{
                    display: 'flex',
                    gap: 8,
                    marginTop: 'auto',
                    paddingTop: 10,
                  }}
                >
                  <button
                    className="btn btn-ghost"
                    style={{ flex: 1 }}
                    onClick={() => handleView(item.id)}
                  >
                    <Eye size={14} /> Xem kết quả
                  </button>
                  <button
                    className="btn btn-danger"
                    onClick={() => handleDelete(item.id)}
                    title="Xóa bản ghi"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div style={{ padding: 48, textAlign: 'center', color: 'var(--text-muted)' }}>
          Chưa có ảnh nào được phân loại. Hãy tải ảnh lên ở mục <strong>Phân loại</strong>.
        </div>
      )}
    </div>
  );
}
