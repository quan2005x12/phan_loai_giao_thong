import { useEffect, useState } from 'react';
import { Car, ScanSearch, History, Cpu } from 'lucide-react';
import { fetchHealth } from './api/client';
import InferenceTab from './components/InferenceTab';
import HistoryTab from './components/HistoryTab';
import ModelInfoTab from './components/ModelInfoTab';

const TABS = [
  { id: 'inference', label: 'Phân loại', icon: ScanSearch },
  { id: 'history', label: 'Lịch sử', icon: History },
  { id: 'model', label: 'Mô hình & Luật', icon: Cpu },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('inference');
  const [health, setHealth] = useState(null);
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [reopenedResult, setReopenedResult] = useState(null);

  useEffect(() => {
    fetchHealth()
      .then((res) => setHealth(res))
      .catch(() => setHealth(null));
  }, []);

  const handleOpenHistoryRecord = (record) => {
    setReopenedResult(record);
    setActiveTab('inference');
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <Car size={22} />
          </div>
          <div>
            <h1>Phân loại Phương tiện Giao thông</h1>
            <p>Nhận diện Ô tô • Xe máy • Xe đạp • Xe buýt • Xe tải</p>
          </div>
        </div>

        <nav className="nav-tabs" aria-label="Điều hướng chính">
          {TABS.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                className={`nav-tab ${activeTab === tab.id ? 'active' : ''}`}
                onClick={() => setActiveTab(tab.id)}
              >
                <Icon size={16} />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="status-pill">
          <span className={`status-dot ${health ? 'online' : 'offline'}`} />
          <span>{health ? 'Sẵn sàng' : 'Chưa kết nối API'}</span>
        </div>
      </header>

      <main className="main-container">
        {activeTab === 'inference' && (
          <InferenceTab
            externalResult={reopenedResult}
            onPredictionSaved={() => setHistoryRefresh((n) => n + 1)}
          />
        )}
        {activeTab === 'history' && (
          <HistoryTab
            refreshSignal={historyRefresh}
            onOpenRecord={handleOpenHistoryRecord}
          />
        )}
        {activeTab === 'model' && <ModelInfoTab />}
      </main>
    </div>
  );
}
