import { useEffect, useState } from 'react';
import { BookOpen, Search, Filter } from 'lucide-react';
import { fetchRules } from '../api/client';

const CLASS_OPTIONS = [
  { value: 'all', label: 'Tất cả 5 lớp phương tiện' },
  { value: 'car', label: 'Ô tô con (car)' },
  { value: 'motorcycle', label: 'Xe máy (motorcycle)' },
  { value: 'bicycle', label: 'Xe đạp (bicycle)' },
  { value: 'bus', label: 'Xe buýt (bus)' },
  { value: 'single_unit_truck', label: 'Xe tải (single_unit_truck)' },
];

export default function RulesTab() {
  const [data, setData] = useState(null);
  const [predictedClass, setPredictedClass] = useState('all');
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState('confidence');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    fetchRules({ predicted_class: predictedClass, search, sort_by: sortBy })
      .then((res) => {
        if (!cancelled) {
          setData(res);
          setError('');
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [predictedClass, search, sortBy]);

  return (
    <div className="card">
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: 12,
          marginBottom: 16,
        }}
      >
        <div className="card-title" style={{ marginBottom: 0 }}>
          <BookOpen size={18} color="#38bdf8" />
          Kho Luật Kết Hợp Phân Lớp (Class Association Rules — Apriori)
        </div>
        {data && (
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <span className="badge">Tổng: {data.total_rules} luật</span>
            <span className="badge badge-success">
              Đang hiển thị: {data.filtered_count}
            </span>
            {data.params?.min_support && (
              <span className="badge badge-warn">
                MinSup={data.params.min_support} • MinConf={data.params.min_confidence} • MinLift={data.params.min_lift}
              </span>
            )}
          </div>
        )}
      </div>

      {/* Filter bar */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1.3fr 1fr 0.8fr',
          gap: 12,
          marginBottom: 16,
        }}
      >
        <div style={{ position: 'relative' }}>
          <Search
            size={15}
            color="#64748b"
            style={{ position: 'absolute', left: 12, top: 12 }}
          />
          <input
            type="text"
            className="text-input"
            style={{ paddingLeft: 34 }}
            placeholder="Tìm đặc trưng vế trái (vd: XeDap_Cao, CauTruc_XeLon)..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <select
          className="select-input"
          value={predictedClass}
          onChange={(e) => setPredictedClass(e.target.value)}
        >
          {CLASS_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>

        <select
          className="select-input"
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
        >
          <option value="confidence">Sắp xếp: Confidence giảm dần</option>
          <option value="lift">Sắp xếp: Lift giảm dần</option>
          <option value="support">Sắp xếp: Support giảm dần</option>
        </select>
      </div>

      {error && <div className="alert-error">{error}</div>}

      {loading ? (
        <div style={{ padding: 32, textAlign: 'center', color: 'var(--text-muted)' }}>
          Đang tải tập luật Apriori...
        </div>
      ) : data && data.rules.length > 0 ? (
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: 52 }}>#</th>
                <th>Điều kiện vế trái (IF Antecedents)</th>
                <th>Kết luận (THEN Class)</th>
                <th>Support</th>
                <th>Confidence</th>
                <th>Lift</th>
              </tr>
            </thead>
            <tbody>
              {data.rules.map((r) => (
                <tr key={r.id}>
                  <td style={{ color: 'var(--text-muted)' }}>{r.id}</td>
                  <td>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                      {r.antecedents.map((a) => (
                        <span className="badge" key={a}>
                          {a}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td>
                    <strong>{r.predicted_label_vi}</strong>{' '}
                    <span style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>
                      ({r.predicted_class})
                    </span>
                  </td>
                  <td>{(r.support * 100).toFixed(2)}%</td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <div className="prob-track" style={{ width: 72 }}>
                        <div
                          className="prob-fill"
                          style={{
                            width: `${Math.min(100, r.confidence * 100)}%`,
                            background: 'linear-gradient(90deg, #059669, #10b981)',
                          }}
                        />
                      </div>
                      <strong>{(r.confidence * 100).toFixed(1)}%</strong>
                    </div>
                  </td>
                  <td>
                    <span className="badge badge-warn">{r.lift.toFixed(2)}×</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div style={{ padding: 32, textAlign: 'center', color: 'var(--text-muted)' }}>
          <Filter size={24} style={{ marginBottom: 8 }} />
          <div>Không có luật nào phù hợp với bộ lọc hiện tại.</div>
        </div>
      )}
    </div>
  );
}
