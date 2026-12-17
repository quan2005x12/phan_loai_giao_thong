import { useEffect, useState } from 'react';
import { BarChart3, Grid, Award } from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
  LineChart,
  Line,
} from 'recharts';
import { fetchAnalytics } from '../api/client';

export default function AnalyticsTab() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchAnalytics()
      .then((res) => setData(res))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: 48, color: 'var(--text-muted)' }}>
        Đang tải số liệu đánh giá mô hình...
      </div>
    );
  }

  if (error) {
    return <div className="alert-error">{error}</div>;
  }

  if (!data || !data.ready) {
    return (
      <div className="card" style={{ textAlign: 'center', padding: 48 }}>
        <div style={{ fontSize: '1rem', fontWeight: 600, marginBottom: 8 }}>
          Chưa có dữ liệu đánh giá (metrics.json)
        </div>
        <div style={{ color: 'var(--text-secondary)', fontSize: '0.88rem' }}>
          Vui lòng chạy lệnh <code>python -m ml.train --max-per-class 200</code> (hoặc 1000) để huấn luyện và tạo bảng đánh giá.
        </div>
      </div>
    );
  }

  const summary = data.apriori_summary;
  const ds = data.dataset_summary;
  const gridSup02 = (data.grid_search || [])
    .filter((r) => Math.abs(r.min_support - 0.02) < 1e-6)
    .sort((a, b) => a.min_confidence - b.min_confidence);

  const labels = data.evaluation?.labels || [];
  const cm = data.evaluation?.confusion_matrix || [];
  const maxCm = Math.max(1, ...cm.flat());

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      {/* KPI Cards */}
      <div className="kpi-grid">
        <div className="kpi-card">
          <span className="kpi-label">Accuracy (Best Rule - CBA)</span>
          <span className="kpi-value" style={{ color: '#38bdf8' }}>
            {summary.accuracy_best_rule}%
          </span>
          <span className="kpi-sub">Weighted Voting: {summary.accuracy_weighted}%</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Macro F1-Score</span>
          <span className="kpi-value" style={{ color: '#10b981' }}>
            {summary.macro_f1_best_rule}%
          </span>
          <span className="kpi-sub">Cân bằng trên 5 lớp phương tiện</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Tỷ lệ phủ luật (Coverage)</span>
          <span className="kpi-value" style={{ color: '#f59e0b' }}>
            {summary.coverage}%
          </span>
          <span className="kpi-sub">Tổng số luật CARs: {summary.total_rules}</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Tập dữ liệu MIO-TCD</span>
          <span className="kpi-value">{ds.total_images} ảnh</span>
          <span className="kpi-sub">
            {ds.n_per_class} ảnh/lớp • Train {ds.train_images} / Test {ds.test_images}
          </span>
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid-charts">
        <div className="card">
          <div className="card-title">
            <BarChart3 size={18} color="#38bdf8" />
            So sánh CLIP + Apriori với các mô hình đối chứng
          </div>
          <div style={{ width: '100%', height: 300 }}>
            <ResponsiveContainer>
              <BarChart
                data={data.baseline_comparison}
                margin={{ top: 10, right: 16, left: -10, bottom: 20 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis
                  dataKey="model"
                  tick={{ fill: '#94a3b8', fontSize: 11 }}
                  interval={0}
                  angle={-12}
                  textAnchor="end"
                  height={60}
                />
                <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    background: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Legend />
                <Bar dataKey="accuracy" name="Accuracy (%)" fill="#0284c7" radius={[4, 4, 0, 0]} />
                <Bar dataKey="macro_f1" name="Macro F1 (%)" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-title">
            <Award size={18} color="#f59e0b" />
            Ảnh hưởng Min Confidence (Min Support = 0.02)
          </div>
          <div style={{ width: '100%', height: 300 }}>
            <ResponsiveContainer>
              <LineChart
                data={gridSup02}
                margin={{ top: 10, right: 16, left: -10, bottom: 10 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis
                  dataKey="min_confidence"
                  tick={{ fill: '#94a3b8', fontSize: 12 }}
                />
                <YAxis domain={[0, 105]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    background: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="accuracy"
                  name="Accuracy (%)"
                  stroke="#38bdf8"
                  strokeWidth={2.5}
                  dot={{ r: 4 }}
                />
                <Line
                  type="monotone"
                  dataKey="coverage"
                  name="Coverage (%)"
                  stroke="#f59e0b"
                  strokeWidth={2.5}
                  strokeDasharray="5 5"
                  dot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Confusion Matrix & Classification Report */}
      <div className="grid-charts">
        <div className="card">
          <div className="card-title">
            <Grid size={18} color="#a855f7" />
            Ma trận nhầm lẫn (Confusion Matrix — Tập Test)
          </div>
          <div
            className="cm-grid"
            style={{
              gridTemplateColumns: `110px repeat(${labels.length}, 1fr)`,
            }}
          >
            <div />
            {labels.map((l) => (
              <div
                key={`head-${l}`}
                style={{
                  textAlign: 'center',
                  fontSize: '0.72rem',
                  color: 'var(--text-secondary)',
                  fontWeight: 600,
                  paddingBottom: 4,
                }}
              >
                {l.replace('single_unit_', '')}
              </div>
            ))}

            {cm.map((row, rIdx) => (
              <>
                <div
                  key={`row-${labels[rIdx]}`}
                  style={{
                    fontSize: '0.75rem',
                    color: 'var(--text-secondary)',
                    display: 'flex',
                    alignItems: 'center',
                    fontWeight: 600,
                  }}
                >
                  {labels[rIdx].replace('single_unit_', '')}
                </div>
                {row.map((val, cIdx) => {
                  const intensity = val / maxCm;
                  const isDiag = rIdx === cIdx;
                  const bg = isDiag
                    ? `rgba(16, 185, 129, ${0.15 + intensity * 0.65})`
                    : `rgba(239, 68, 68, ${intensity * 0.55})`;
                  return (
                    <div
                      key={`${rIdx}-${cIdx}`}
                      className="cm-cell"
                      style={{
                        background: bg,
                        border: '1px solid rgba(255,255,255,0.06)',
                      }}
                    >
                      {val}
                    </div>
                  );
                })}
              </>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="card-title">Báo cáo chi tiết từng lớp (Best Rule - CBA)</div>
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Lớp phương tiện</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1-Score</th>
                  <th>Support</th>
                </tr>
              </thead>
              <tbody>
                {(data.evaluation?.per_class_report || []).map((row) => (
                  <tr key={row.class_name}>
                    <td>
                      <strong>
                        {data.class_labels_vi?.[row.class_name] || row.class_name}
                      </strong>{' '}
                      <span style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>
                        ({row.class_name})
                      </span>
                    </td>
                    <td>{row.precision}%</td>
                    <td>{row.recall}%</td>
                    <td>
                      <strong style={{ color: '#38bdf8' }}>{row.f1_score}%</strong>
                    </td>
                    <td>{row.support}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
