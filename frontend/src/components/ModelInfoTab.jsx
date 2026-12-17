import { useState } from 'react';
import RulesTab from './RulesTab';
import AnalyticsTab from './AnalyticsTab';

export default function ModelInfoTab() {
  const [section, setSection] = useState('rules');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <div style={{ display: 'flex', gap: 8 }}>
        <button
          className={`btn ${section === 'rules' ? 'btn-primary' : 'btn-ghost'}`}
          onClick={() => setSection('rules')}
        >
          Tập luật phân loại
        </button>
        <button
          className={`btn ${section === 'metrics' ? 'btn-primary' : 'btn-ghost'}`}
          onClick={() => setSection('metrics')}
        >
          Đánh giá mô hình
        </button>
      </div>

      {section === 'rules' ? <RulesTab /> : <AnalyticsTab />}
    </div>
  );
}
