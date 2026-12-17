import { useRef, useState } from 'react';
import {
  Upload,
  ScanSearch,
  Sparkles,
  SlidersHorizontal,
  ImagePlus,
  CheckCircle2,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { predictImage } from '../api/client';
import { formatRuleItem } from '../utils/labels';

const TYPE_LABEL_MAP = {
  Oto: 'Ô tô con',
  XeMay: 'Xe máy',
  XeDap: 'Xe đạp',
  XeBuyt: 'Xe buýt',
  XeTai: 'Xe tải',
};

const STRUCT_LABEL_MAP = {
  CauTruc_2Banh: 'Xe 2 bánh',
  CauTruc_4BanhNho: 'Xe 4 bánh nhỏ',
  CauTruc_XeLon: 'Xe cỡ lớn',
};

export default function InferenceTab({ externalResult, onPredictionSaved }) {
  const fileInputRef = useRef(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [mode, setMode] = useState('auto');
  const [method, setMethod] = useState('best_rule');
  const [minClipConf, setMinClipConf] = useState(0.45);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [showExplain, setShowExplain] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [localResult, setLocalResult] = useState(null);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [dragOver, setDragOver] = useState(false);

  const result = localResult || externalResult;
  const activeVehicle =
    result && result.vehicles && result.vehicles[selectedIdx]
      ? result.vehicles[selectedIdx]
      : result?.vehicles?.[0] || null;

  const handleFilePick = (file) => {
    if (!file) return;
    setSelectedFile(file);
    setLocalResult(null);
    setError('');
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleFilePick(file);
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    setLoading(true);
    setError('');
    try {
      const data = await predictImage({
        file: selectedFile,
        mode,
        method,
        minClipConf,
      });
      setLocalResult(data);
      setSelectedIdx(0);
      if (onPredictionSaved) onPredictionSaved();
    } catch (err) {
      setError(err.message || 'Không thể phân loại ảnh.');
    } finally {
      setLoading(false);
    }
  };

  const displayImage = result ? result.annotated_image_base64 : previewUrl;

  return (
    <div className="workspace-grid">
      {/* Khung ảnh & Thao tác */}
      <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 10,
          }}
        >
          <div className="card-title" style={{ marginBottom: 0 }}>
            <ScanSearch size={18} color="#38bdf8" />
            Ảnh đầu vào
          </div>

          {displayImage && (
            <button
              className="btn btn-ghost"
              onClick={() => fileInputRef.current?.click()}
            >
              <ImagePlus size={14} /> Chọn ảnh khác
            </button>
          )}
        </div>

        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/bmp,image/webp"
          style={{ display: 'none' }}
          onChange={(e) => handleFilePick(e.target.files?.[0])}
        />

        {displayImage ? (
          <div className="preview-frame">
            <img
              src={displayImage}
              alt="Ảnh phương tiện giao thông"
              className="preview-img"
            />
          </div>
        ) : (
          <div
            className={`dropzone ${dragOver ? 'drag-over' : ''}`}
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
          >
            <Upload size={36} color="#38bdf8" style={{ marginBottom: 12 }} />
            <div style={{ fontWeight: 600, fontSize: '0.98rem' }}>
              Kéo thả hoặc nhấn để chọn ảnh giao thông
            </div>
            <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginTop: 6 }}>
              JPG, PNG, WEBP
            </div>
          </div>
        )}

        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <button
            className="btn btn-primary"
            style={{ flex: 1 }}
            disabled={!selectedFile || loading}
            onClick={handleAnalyze}
          >
            <Sparkles size={16} />
            {loading ? 'Đang phân loại...' : 'Phân loại phương tiện'}
          </button>

          <button
            className="btn btn-ghost"
            style={{ padding: '10px 14px' }}
            onClick={() => setShowAdvanced((v) => !v)}
          >
            <SlidersHorizontal size={15} />
            <span>Tùy chọn</span>
            {showAdvanced ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </div>

        {showAdvanced && (
          <div
            style={{
              background: 'var(--bg-input)',
              border: '1px solid var(--border)',
              borderRadius: 10,
              padding: 14,
            }}
          >
            <div className="controls-grid">
              <div className="field">
                <label>Chế độ ảnh</label>
                <select
                  className="select-input"
                  value={mode}
                  onChange={(e) => setMode(e.target.value)}
                >
                  <option value="auto">Tự động</option>
                  <option value="street">Ảnh đường phố</option>
                  <option value="crop">Ảnh cận cảnh</option>
                </select>
              </div>

              <div className="field">
                <label>Cách áp luật</label>
                <select
                  className="select-input"
                  value={method}
                  onChange={(e) => setMethod(e.target.value)}
                >
                  <option value="best_rule">Luật mạnh nhất</option>
                  <option value="weighted">Tổng hợp trọng số</option>
                </select>
              </div>
            </div>

            <div className="slider-wrap">
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  fontSize: '0.82rem',
                  marginBottom: 4,
                }}
              >
                <span style={{ color: 'var(--text-secondary)' }}>Ngưỡng lọc ảnh mờ</span>
                <strong style={{ color: '#38bdf8' }}>{minClipConf.toFixed(2)}</strong>
              </div>
              <input
                type="range"
                min="0.20"
                max="0.80"
                step="0.05"
                value={minClipConf}
                onChange={(e) => setMinClipConf(parseFloat(e.target.value))}
                className="slider-input"
              />
            </div>
          </div>
        )}

        {error && <div className="alert-error">{error}</div>}
      </div>

      {/* Kết quả phân loại */}
      <div className="card">
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: 14,
            flexWrap: 'wrap',
            gap: 8,
          }}
        >
          <div className="card-title" style={{ marginBottom: 0 }}>
            Kết quả phân loại
          </div>
          {result && (
            <div style={{ display: 'flex', gap: 8 }}>
              <span className="badge badge-success">
                <CheckCircle2 size={13} style={{ marginRight: 4 }} />
                {result.valid_vehicles} phương tiện
              </span>
              {result.uncertain_vehicles > 0 && (
                <span className="badge badge-warn">
                  <AlertTriangle size={13} style={{ marginRight: 4 }} />
                  {result.uncertain_vehicles} mờ
                </span>
              )}
            </div>
          )}
        </div>

        {result ? (
          <>
            {result.vehicles.length > 1 && (
              <div className="vehicle-pills" style={{ marginBottom: 16 }}>
                {result.vehicles.map((v, i) => (
                  <button
                    key={v.index}
                    className={`vehicle-pill ${i === selectedIdx ? 'selected' : ''}`}
                    onClick={() => setSelectedIdx(i)}
                  >
                    <span className="color-swatch" style={{ background: v.color }} />
                    <strong>#{v.index}</strong>
                    <span>{v.predicted_label_vi}</span>
                  </button>
                ))}
              </div>
            )}

            {activeVehicle && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
                <div className="result-hero">
                  <img
                    src={activeVehicle.crop_image_base64}
                    alt={`Phương tiện #${activeVehicle.index}`}
                    className="result-crop-img"
                    style={{ border: `2px solid ${activeVehicle.color}` }}
                  />
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                      Phương tiện #{activeVehicle.index}
                    </div>
                    <div
                      style={{
                        fontSize: '1.45rem',
                        fontWeight: 700,
                        color: activeVehicle.color,
                        lineHeight: 1.2,
                      }}
                    >
                      {activeVehicle.predicted_label_vi}
                    </div>
                    <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                      Độ tin cậy:{' '}
                      <strong style={{ color: '#f8fafc' }}>
                        {(activeVehicle.max_clip_prob * 100).toFixed(1)}%
                      </strong>
                    </div>
                  </div>
                </div>

                <div>
                  <div
                    style={{
                      fontSize: '0.82rem',
                      fontWeight: 600,
                      marginBottom: 10,
                      color: 'var(--text-secondary)',
                    }}
                  >
                    Xác suất theo loại phương tiện
                  </div>
                  {Object.entries(activeVehicle.clip_type_probs).map(([k, val]) => (
                    <div className="prob-bar-row" key={k}>
                      <span>{TYPE_LABEL_MAP[k] || k}</span>
                      <div className="prob-track">
                        <div
                          className="prob-fill"
                          style={{ width: `${Math.min(100, val * 100)}%` }}
                        />
                      </div>
                      <span style={{ textAlign: 'right', fontWeight: 600 }}>
                        {(val * 100).toFixed(1)}%
                      </span>
                    </div>
                  ))}
                </div>

                <div style={{ borderTop: '1px solid var(--border)', paddingTop: 14 }}>
                  <button
                    className="btn btn-ghost"
                    style={{ width: '100%', justifyContent: 'space-between' }}
                    onClick={() => setShowExplain((v) => !v)}
                  >
                    <span>Chi tiết luật phân loại</span>
                    {showExplain ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                  </button>

                  {showExplain && (
                    <div style={{ marginTop: 14, display: 'flex', flexDirection: 'column', gap: 14 }}>
                      <div>
                        <div
                          style={{
                            fontSize: '0.78rem',
                            color: 'var(--text-secondary)',
                            marginBottom: 8,
                          }}
                        >
                          Đặc điểm cấu trúc
                        </div>
                        {Object.entries(activeVehicle.clip_struct_probs).map(([k, val]) => (
                          <div className="prob-bar-row" key={k} style={{ marginBottom: 6 }}>
                            <span style={{ fontSize: '0.8rem' }}>
                              {STRUCT_LABEL_MAP[k] || k}
                            </span>
                            <div className="prob-track">
                              <div
                                className="prob-fill"
                                style={{
                                  width: `${Math.min(100, val * 100)}%`,
                                  background: 'linear-gradient(90deg, #059669, #10b981)',
                                }}
                              />
                            </div>
                            <span style={{ textAlign: 'right', fontSize: '0.8rem' }}>
                              {(val * 100).toFixed(0)}%
                            </span>
                          </div>
                        ))}
                      </div>

                      <div>
                        <div
                          style={{
                            fontSize: '0.78rem',
                            color: 'var(--text-secondary)',
                            marginBottom: 8,
                          }}
                        >
                          Đặc trưng kích hoạt
                        </div>
                        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                          {activeVehicle.transaction_items.map((item) => (
                            <span className="badge" key={item}>
                              {formatRuleItem(item)}
                            </span>
                          ))}
                        </div>
                      </div>

                      {activeVehicle.matched_rules.length > 0 ? (
                        <div className="data-table-wrap" style={{ marginTop: 0 }}>
                          <table className="data-table">
                            <thead>
                              <tr>
                                <th>Điều kiện (IF)</th>
                                <th>Kết luận</th>
                                <th>Support</th>
                                <th>Confidence</th>
                              </tr>
                            </thead>
                            <tbody>
                              {activeVehicle.matched_rules.slice(0, 5).map((r, idx) => (
                                <tr
                                  key={r.id}
                                  className={idx === 0 ? 'best-rule-row' : ''}
                                >
                                  <td>
                                    {r.antecedents.map(formatRuleItem).join(' + ')}
                                  </td>
                                  <td>
                                    <strong>{r.predicted_label_vi}</strong>
                                  </td>
                                  <td>{(r.support * 100).toFixed(1)}%</td>
                                  <td>
                                    <strong>{(r.confidence * 100).toFixed(1)}%</strong>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      ) : (
                        <div
                          style={{
                            padding: 12,
                            borderRadius: 8,
                            background: 'var(--bg-input)',
                            color: 'var(--text-muted)',
                            fontSize: '0.82rem',
                          }}
                        >
                          {activeVehicle.is_uncertain
                            ? 'Ảnh quá mờ nên không áp dụng nhãn.'
                            : 'Áp dụng nhãn mặc định.'}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            )}
          </>
        ) : (
          <div
            style={{
              padding: '96px 20px',
              textAlign: 'center',
              color: 'var(--text-muted)',
              fontSize: '0.9rem',
            }}
          >
            Tải ảnh lên và nhấn <strong>Phân loại phương tiện</strong> để xem kết quả.
          </div>
        )}
      </div>
    </div>
  );
}
