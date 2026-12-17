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
  Clock,
} from 'lucide-react';
import { predictImage } from '../api/client';

const TYPE_LABEL_MAP = {
  Oto: 'Ô tô con',
  XeMay: 'Xe máy',
  XeDap: 'Xe đạp',
  XeBuyt: 'Xe buýt',
  XeTai: 'Xe tải',
};

const STRUCT_LABEL_MAP = {
  CauTruc_2Banh: 'Xe 2 bánh nhỏ gọn',
  CauTruc_4BanhNho: 'Xe 4 bánh cỡ vừa',
  CauTruc_XeLon: 'Xe cỡ lớn / thương mại',
};

export default function InferenceTab({ externalResult, onPredictionSaved }) {
  const fileInputRef = useRef(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [mode, setMode] = useState('auto');
  const [method, setMethod] = useState('best_rule');
  const [minClipConf, setMinClipConf] = useState(0.45);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [showExplain, setShowExplain] = useState(true);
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
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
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
    <div className="grid-2">
      {/* Cột trái: Khung ảnh chính & điều khiển phân loại */}
      <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 10,
            flexWrap: 'wrap',
          }}
        >
          <div className="card-title" style={{ marginBottom: 0 }}>
            <ScanSearch size={18} color="#38bdf8" />
            Ảnh giao thông cần phân loại
          </div>

          <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
            {result && (
              <span
                style={{
                  fontSize: '0.78rem',
                  color: 'var(--text-muted)',
                  display: 'flex',
                  alignItems: 'center',
                  gap: 4,
                }}
              >
                <Clock size={13} /> {result.processing_time_ms} ms
              </span>
            )}
            {displayImage && (
              <button
                className="btn btn-ghost"
                onClick={() => fileInputRef.current?.click()}
              >
                <ImagePlus size={14} /> Chọn ảnh khác
              </button>
            )}
          </div>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/bmp,image/webp"
          style={{ display: 'none' }}
          onChange={(e) => handleFilePick(e.target.files?.[0])}
        />

        {displayImage ? (
          <div style={{ position: 'relative' }}>
            <img
              src={displayImage}
              alt="Traffic vehicle classification"
              className="preview-img"
              style={{ maxHeight: 500 }}
            />
          </div>
        ) : (
          <div
            className={`dropzone ${dragOver ? 'drag-over' : ''}`}
            style={{ padding: '72px 24px' }}
            onClick={() => fileInputRef.current?.click()}
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={handleDrop}
          >
            <Upload size={38} color="#38bdf8" style={{ marginBottom: 12 }} />
            <div style={{ fontWeight: 600, fontSize: '1rem' }}>
              Kéo thả ảnh giao thông vào đây hoặc nhấn để tải lên
            </div>
            <div
              style={{
                fontSize: '0.84rem',
                color: 'var(--text-secondary)',
                marginTop: 6,
              }}
            >
              Hỗ trợ ảnh đường phố nhiều phương tiện hoặc ảnh chụp cận cảnh 1 phương tiện (JPG, PNG, WEBP)
            </div>
          </div>
        )}

        {/* Thanh hành động chính */}
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <button
            className="btn btn-primary"
            style={{ marginTop: 0, flex: 1 }}
            disabled={!selectedFile || loading}
            onClick={handleAnalyze}
          >
            <Sparkles size={17} />
            {loading ? 'Đang nhận diện và phân loại...' : 'Phân loại phương tiện'}
          </button>

          <button
            className="btn btn-ghost"
            style={{ padding: '10px 14px' }}
            onClick={() => setShowAdvanced((v) => !v)}
            title="Tùy chỉnh tham số nhận diện"
          >
            <SlidersHorizontal size={15} />
            <span>Tùy chọn</span>
            {showAdvanced ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          </button>
        </div>

        {/* Cài đặt nâng cao thu gọn */}
        {showAdvanced && (
          <div
            style={{
              background: 'var(--bg-input)',
              border: '1px solid var(--border)',
              borderRadius: 10,
              padding: 14,
            }}
          >
            <div className="controls-grid" style={{ marginTop: 0 }}>
              <div className="field">
                <label>Chế độ xử lý ảnh</label>
                <select
                  className="select-input"
                  value={mode}
                  onChange={(e) => setMode(e.target.value)}
                >
                  <option value="auto">Tự động (Đường phố / Cận cảnh)</option>
                  <option value="street">Ảnh đường phố (nhiều xe)</option>
                  <option value="crop">Ảnh cận cảnh (1 xe)</option>
                </select>
              </div>

              <div className="field">
                <label>Phương pháp áp luật</label>
                <select
                  className="select-input"
                  value={method}
                  onChange={(e) => setMethod(e.target.value)}
                >
                  <option value="best_rule">Luật mạnh nhất (Best Rule)</option>
                  <option value="weighted">Tổng hợp trọng số luật</option>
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
                <span style={{ color: 'var(--text-secondary)' }}>
                  Ngưỡng lọc phương tiện quá mờ
                </span>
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

        {error && <div className="alert-error" style={{ marginTop: 0 }}>{error}</div>}
      </div>

      {/* Cột phải: Danh sách phương tiện & Chi tiết phân loại */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
        <div className="card">
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              marginBottom: 12,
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
                  {result.valid_vehicles} phương tiện rõ
                </span>
                {result.uncertain_vehicles > 0 && (
                  <span className="badge badge-warn">
                    <AlertTriangle size={13} style={{ marginRight: 4 }} />
                    {result.uncertain_vehicles} quá mờ
                  </span>
                )}
              </div>
            )}
          </div>

          {result ? (
            <>
              <div className="vehicle-pills" style={{ marginTop: 0 }}>
                {result.vehicles.map((v, i) => (
                  <button
                    key={v.index}
                    className={`vehicle-pill ${i === selectedIdx ? 'selected' : ''}`}
                    onClick={() => setSelectedIdx(i)}
                  >
                    <span
                      className="color-swatch"
                      style={{ background: v.color }}
                    />
                    <strong>#{v.index}</strong>
                    <span>{v.predicted_label_vi}</span>
                    <span style={{ color: 'var(--text-muted)' }}>
                      {Math.round(v.max_clip_prob * 100)}%
                    </span>
                  </button>
                ))}
              </div>

              {activeVehicle && (
                <div style={{ marginTop: 18 }}>
                  {/* Thẻ kết quả chính của xe đang chọn */}
                  <div
                    style={{
                      display: 'flex',
                      gap: 16,
                      alignItems: 'center',
                      background: 'var(--bg-input)',
                      padding: 14,
                      borderRadius: 10,
                      border: '1px solid var(--border)',
                    }}
                  >
                    <img
                      src={activeVehicle.crop_image_base64}
                      alt={`Phương tiện #${activeVehicle.index}`}
                      style={{
                        width: 104,
                        height: 104,
                        objectFit: 'cover',
                        borderRadius: 8,
                        border: `2px solid ${activeVehicle.color}`,
                        flexShrink: 0,
                      }}
                    />
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                        PHƯƠNG TIỆN #{activeVehicle.index}
                      </div>
                      <div
                        style={{
                          fontSize: '1.4rem',
                          fontWeight: 700,
                          color: activeVehicle.color,
                        }}
                      >
                        {activeVehicle.predicted_label_vi}
                      </div>
                      <div style={{ fontSize: '0.84rem', color: 'var(--text-secondary)' }}>
                        Độ tin cậy nhận diện:{' '}
                        <strong style={{ color: '#f8fafc' }}>
                          {(activeVehicle.max_clip_prob * 100).toFixed(1)}%
                        </strong>
                      </div>
                    </div>
                  </div>

                  {/* Thanh xác suất từng loại phương tiện */}
                  <div style={{ marginTop: 18 }}>
                    <div
                      style={{
                        fontSize: '0.82rem',
                        fontWeight: 600,
                        marginBottom: 10,
                        color: 'var(--text-secondary)',
                      }}
                    >
                      Xác suất theo từng loại phương tiện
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

                  {/* Phần giải thích luật Apriori có thể đóng mở gọn */}
                  <div style={{ marginTop: 18, borderTop: '1px solid var(--border)', paddingTop: 14 }}>
                    <button
                      className="btn btn-ghost"
                      style={{
                        width: '100%',
                        justifyContent: 'space-between',
                        padding: '8px 12px',
                      }}
                      onClick={() => setShowExplain((v) => !v)}
                    >
                      <span>
                        Cơ sở phân loại (Đặc điểm nhận diện & Luật Apriori)
                      </span>
                      {showExplain ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                    </button>

                    {showExplain && (
                      <div style={{ marginTop: 12 }}>
                        <div style={{ marginBottom: 12 }}>
                          <div
                            style={{
                              fontSize: '0.78rem',
                              color: 'var(--text-secondary)',
                              marginBottom: 6,
                            }}
                          >
                            Đặc điểm cấu trúc:
                          </div>
                          {Object.entries(activeVehicle.clip_struct_probs).map(([k, val]) => (
                            <div className="prob-bar-row" key={k} style={{ marginBottom: 5 }}>
                              <span style={{ fontSize: '0.78rem' }}>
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
                              <span style={{ textAlign: 'right', fontSize: '0.78rem' }}>
                                {(val * 100).toFixed(0)}%
                              </span>
                            </div>
                          ))}
                        </div>

                        <div style={{ marginBottom: 12 }}>
                          <div
                            style={{
                              fontSize: '0.78rem',
                              color: 'var(--text-secondary)',
                              marginBottom: 6,
                            }}
                          >
                            Đặc trưng kích hoạt:
                          </div>
                          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                            {activeVehicle.transaction_items.map((item) => (
                              <span className="badge" key={item}>
                                {item}
                              </span>
                            ))}
                          </div>
                        </div>

                        {activeVehicle.matched_rules.length > 0 ? (
                          <div className="data-table-wrap">
                            <table className="data-table">
                              <thead>
                                <tr>
                                  <th>Luật áp dụng (IF)</th>
                                  <th>Kết luận</th>
                                  <th>Conf</th>
                                  <th>Lift</th>
                                </tr>
                              </thead>
                              <tbody>
                                {activeVehicle.matched_rules.slice(0, 5).map((r, idx) => (
                                  <tr
                                    key={r.id}
                                    className={idx === 0 ? 'best-rule-row' : ''}
                                  >
                                    <td>{r.antecedents.join(' + ')}</td>
                                    <td>
                                      <strong>{r.predicted_label_vi}</strong>
                                    </td>
                                    <td>{(r.confidence * 100).toFixed(1)}%</td>
                                    <td>{r.lift.toFixed(2)}</td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        ) : (
                          <div
                            style={{
                              padding: 10,
                              borderRadius: 8,
                              background: 'var(--bg-input)',
                              color: 'var(--text-muted)',
                              fontSize: '0.82rem',
                            }}
                          >
                            {activeVehicle.is_uncertain
                              ? 'Phương tiện quá mờ (dưới ngưỡng tự tin) nên hệ thống không ép nhãn.'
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
                padding: '64px 20px',
                textAlign: 'center',
                color: 'var(--text-muted)',
                fontSize: '0.9rem',
              }}
            >
              Hãy tải ảnh lên bên trái và nhấn <strong>Phân loại phương tiện</strong> để xem kết quả.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
