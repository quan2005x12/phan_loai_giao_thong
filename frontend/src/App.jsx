import { useState } from 'react';
import { CarFront, ScanSearch, History, Layers } from 'lucide-react';
import InferenceTab from './components/InferenceTab';
import HistoryTab from './components/HistoryTab';
import ModelInfoTab from './components/ModelInfoTab';

const TABS = [
  { id: 'inference', label: 'Phân loại', icon: ScanSearch },
  { id: 'history', label: 'Lịch sử', icon: History },
  { id: 'model', label: 'Luật & Đánh giá', icon: Layers },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('inference');
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [reopenedResult, setReopenedResult] = useState(null);

  const handleOpenHistoryRecord = (record) => {
    setReopenedResult(record);
    setActiveTab('inference');
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-icon">
              <CarFront size={20} strokeWidth={2.2} />
            </div>
            <span className="brand-title">Phân loại Phương tiện Giao thông</span>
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
