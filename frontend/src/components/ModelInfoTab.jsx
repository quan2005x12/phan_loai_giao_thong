import { useState } from 'react';
import RulesTab from './RulesTab';
import AnalyticsTab from './AnalyticsTab';

export default function ModelInfoTab() {
  const [section, setSection] = useState('rules');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', gap: 8 }}>
        <button
          className={`btn ${section === 'rules' ? 'btn-primary' : 'btn-ghost'}`}
          style={{ width: 'auto', marginTop: 0 }}
          onClick={() => setSection('rules')}
        >
          Tập luật phân loại (Apriori)
        </button>
        <button
          className={`btn ${section === 'metrics' ? 'btn-primary' : 'btn-ghost'}`}
          style={{ width: 'auto', marginTop: 0 }}
          onClick={() => setSection('metrics')}
        >
          Hiệu năng & Đánh giá mô hình
        </button>
      </div>

      {section === 'rules' ? <RulesTab /> : <AnalyticsTab />}
    </div>
  );
}
