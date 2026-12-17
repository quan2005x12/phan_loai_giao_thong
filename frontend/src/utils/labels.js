export const CLASS_LABELS_VI = {
  car: 'Ô tô con',
  motorcycle: 'Xe máy',
  bicycle: 'Xe đạp',
  bus: 'Xe buýt',
  single_unit_truck: 'Xe tải',
  Khong_Ro: 'Không rõ',
};

const GROUP_NAME_VI = {
  Oto: 'Ô tô',
  XeMay: 'Xe máy',
  XeDap: 'Xe đạp',
  XeBuyt: 'Xe buýt',
  XeTai: 'Xe tải',
};

const ITEM_EXACT_VI = {
  CauTruc_2Banh: 'Cấu trúc: 2 bánh',
  CauTruc_4BanhNho: 'Cấu trúc: 4 bánh nhỏ',
  CauTruc_XeLon: 'Cấu trúc: Xe lớn',
};

export function formatRuleItem(item) {
  if (ITEM_EXACT_VI[item]) return ITEM_EXACT_VI[item];
  if (item.startsWith('NoiTroi_')) {
    const grp = item.replace('NoiTroi_', '');
    return `Nổi trội: ${GROUP_NAME_VI[grp] || grp}`;
  }
  if (item.endsWith('_Cao')) {
    const grp = item.replace('_Cao', '');
    return `${GROUP_NAME_VI[grp] || grp}: Cao`;
  }
  if (item.endsWith('_TrungBinh')) {
    const grp = item.replace('_TrungBinh', '');
    return `${GROUP_NAME_VI[grp] || grp}: Trung bình`;
  }
  return item;
}
