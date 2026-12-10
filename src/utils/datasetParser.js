import * as XLSX from 'xlsx';
import { analyzeDataset, getQualityTier, isCellEmpty } from './datasetAnalytics.js';

const SUPPORTED_EXTENSIONS = new Set(['csv', 'xlsx', 'xls', 'json']);

/**
 * Format byte size into KB or MB (or GB for huge files).
 */
export function formatFileSize(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0.0 KB';
  if (bytes < 1024 * 1024) return `${Math.max(0.1, bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
}

/**
 * Format a Date instance as "10 Dec 2026, 07:42 PM".
 */
export function formatUploadTimestamp(date = new Date()) {
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const day = String(date.getDate()).padStart(2, '0');
  const month = months[date.getMonth()];
  const year = date.getFullYear();
  let hours = date.getHours();
  const minutes = String(date.getMinutes()).padStart(2, '0');
  const ampm = hours >= 12 ? 'PM' : 'AM';
  hours = hours % 12 || 12;
  const paddedHours = String(hours).padStart(2, '0');
  return `${day} ${month} ${year}, ${paddedHours}:${minutes} ${ampm}`;
}

/**
 * Derive file type metadata from a standard dataset filename extension.
 */
export function getFileTypeInfo(filename = '') {
  const ext = filename.split('.').pop()?.toLowerCase() || '';
  switch (ext) {
    case 'xlsx':
      return { ext, label: 'Excel (.xlsx)', shortLabel: 'Excel (.xlsx)', exportFormat: 'csv' };
    case 'xls':
      return { ext, label: 'Excel (.xls)', shortLabel: 'Excel (.xls)', exportFormat: 'csv' };
    case 'csv':
      return { ext, label: 'CSV (.csv)', shortLabel: 'CSV (.csv)', exportFormat: 'csv' };
    case 'json':
      return { ext, label: 'JSON (.json)', shortLabel: 'JSON (.json)', exportFormat: 'json' };
    default:
      return { ext, label: 'Data File', shortLabel: ext ? ext.toUpperCase() : 'Unknown', exportFormat: 'csv' };
  }
}

/**
 * Compute cell completeness percentage and quality tier safely across all rows and columns.
 */
export function computeDataQuality(rows, columns) {
  if (!Array.isArray(rows) || !Array.isArray(columns) || rows.length === 0 || columns.length === 0) {
    return {
      percent: '0.0%',
      completeness: 0,
      label: 'Needs Cleaning',
      color: '#EF4444',
      totalCells: 0,
      nonEmptyCells: 0,
      missingCells: 0,
    };
  }
  const totalCells = rows.length * columns.length;
  let nonEmptyCells = 0;
  for (const row of rows) {
    for (const col of columns) {
      if (!isCellEmpty(row[col])) {
        nonEmptyCells += 1;
      }
    }
  }
  const missingCells = Math.max(0, totalCells - nonEmptyCells);
  const pct = totalCells > 0 ? (nonEmptyCells / totalCells) * 100 : 0;
  const tier = getQualityTier(pct);
  return {
    percent: `${pct.toFixed(1)}%`,
    completeness: pct,
    label: tier.label,
    color: tier.color,
    totalCells,
    nonEmptyCells,
    missingCells,
  };
}

function normalizeCellValue(val) {
  if (val === null || val === undefined) return '';
  if (typeof val === 'number' || typeof val === 'boolean') return val;
  if (val instanceof Date) {
    if (Number.isNaN(val.getTime())) return '';
    // Absorb Excel serial floating-point rounding near midnight without UTC shift
    const adjusted = new Date(val.getTime() + 1000);
    const y = adjusted.getFullYear();
    const m = String(adjusted.getMonth() + 1).padStart(2, '0');
    const d = String(adjusted.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}`;
  }
  if (typeof val === 'object') return JSON.stringify(val);
  return val;
}

/**
 * Compute row comparison stats against a previous session dataset when available.
 */
export function buildRowComparisonStats(rowCount, previousRowCount = null) {
  if (previousRowCount === null || previousRowCount === undefined) {
    return {
      value: rowCount.toLocaleString(),
      supportingText: 'Initial upload',
      change: null,
      changeColor: '#00CE55',
    };
  }

  const diff = rowCount - previousRowCount;
  let change = '0.0%';
  if (previousRowCount > 0) {
    const pct = (diff / previousRowCount) * 100;
    const sign = pct > 0 ? '+' : '';
    change = `${sign}${pct.toFixed(1)}%`;
  } else if (diff > 0) {
    change = '+100.0%';
  }

  return {
    value: rowCount.toLocaleString(),
    supportingText: 'vs previous file',
    change,
    changeColor: diff >= 0 ? '#00CE55' : '#EF4444',
  };
}

/**
 * Build a unified dataset model consumed by DatasetOverview, DataPreview,
 * FileInformation, DashboardView, and Export utilities.
 */
export function buildDatasetModel({
  id,
  filename,
  displayFileName,
  fileSizeText,
  fileSizeBytes = 0,
  uploadedAt,
  uploadedText,
  uploadedBy = 'You',
  dataSource = 'Manual Upload',
  status = 'Analyzed',
  worksheetName = null,
  availableSheets = null,
  duplicateColumns = [],
  columns,
  rows,
  isDefault = false,
  fileTypeOverride = null,
  overrideStats = null,
  previousRowCount = null,
}) {
  const typeInfo = fileTypeOverride || getFileTypeInfo(filename);
  const sizeStr = fileSizeText || formatFileSize(fileSizeBytes);
  const resolvedDate = uploadedAt instanceof Date ? uploadedAt : new Date(uploadedAt ?? Date.now());
  const validDate = Number.isNaN(resolvedDate.getTime()) ? new Date() : resolvedDate;
  const uploadedStr = uploadedText || formatUploadTimestamp(validDate);
  const subtitle = isDefault
    ? `Uploaded on ${uploadedStr} | ${sizeStr} | ${typeInfo.label}`
    : `Uploaded on ${uploadedStr} | ${sizeStr} | ${typeInfo.shortLabel}`;

  const quality = computeDataQuality(rows, columns);
  const analytics = analyzeDataset({ columns, rows });

  const stats = overrideStats || {
    rows: buildRowComparisonStats(rows.length, previousRowCount),
    columns: {
      value: String(columns.length),
      supportingText: 'Detected fields',
      additionalValue: 'Active',
      additionalValueColor: '#5353F6',
    },
    fileSize: {
      value: sizeStr,
      supportingText: typeInfo.shortLabel,
      additionalValue: 'Parsed',
      additionalValueColor: '#5353F6',
    },
    quality: {
      value: quality.percent,
      supportingText: quality.label,
      change: quality.percent,
      changeColor: quality.color,
    },
  };

  const fileMetadata = {
    fileName: displayFileName || filename,
    fileExtension: typeInfo.ext,
    fileType: typeInfo.shortLabel,
    fileSize: sizeStr,
    fileSizeBytes,
    uploadedAt: uploadedStr,
    uploadedAtIso: validDate.toISOString(),
    uploadedBy,
    dataSource,
    status,
    worksheetName: worksheetName || null,
    availableSheets: Array.isArray(availableSheets) ? availableSheets : null,
  };

  const metadataRows = [
    { label: 'File Name', value: fileMetadata.fileName },
    { label: 'File Type', value: typeInfo.shortLabel },
    { label: 'Uploaded', value: uploadedStr },
    { label: 'Uploaded By', value: uploadedBy },
    { label: 'Data Source', value: dataSource },
    ...(worksheetName ? [{ label: 'Worksheet', value: worksheetName }] : []),
    { label: 'Status', value: status, isStatus: true },
  ];

  const statistics = {
    rowCount: rows.length,
    columnCount: columns.length,
    totalCells: quality.totalCells,
    nonEmptyCells: quality.nonEmptyCells,
    missingCells: quality.missingCells,
    completeness: quality.completeness,
    completenessText: quality.percent,
    qualityLabel: quality.label,
    duplicateRows: analytics.duplicateRowCount,
    duplicateColumns,
  };

  return {
    id,
    filename,
    subtitle,
    status,
    isDefault,
    exportFormat: typeInfo.exportFormat,
    fileMetadata,
    headers: columns,
    columns,
    rows,
    statistics,
    columnProfiles: analytics.columnProfiles,
    analytics,
    stats,
    fileInfo: {
      filename,
      subtitle,
      worksheetName: worksheetName || null,
      metadata: metadataRows,
    },
  };
}

function makeUniqueHeaders(rawHeaders) {
  const columns = [];
  const usedNames = new Set();
  const duplicateColumns = [];

  for (let i = 0; i < rawHeaders.length; i += 1) {
    const raw = rawHeaders[i];
    const baseName = raw === null || raw === undefined || String(raw).trim() === ''
      ? `Column ${i + 1}`
      : String(raw).trim();

    if (!usedNames.has(baseName)) {
      usedNames.add(baseName);
      columns.push(baseName);
    } else {
      if (!duplicateColumns.includes(baseName)) {
        duplicateColumns.push(baseName);
      }
      let suffix = 2;
      let candidate = `${baseName} (${suffix})`;
      while (usedNames.has(candidate)) {
        suffix += 1;
        candidate = `${baseName} (${suffix})`;
      }
      usedNames.add(candidate);
      columns.push(candidate);
    }
  }

  return { columns, duplicateColumns };
}

function extractSheetMatrix(sheet) {
  if (!sheet || !sheet['!ref']) {
    return { isEmpty: true, columns: [], rows: [], duplicateColumns: [] };
  }

  const rawMatrix = XLSX.utils.sheet_to_json(sheet, {
    header: 1,
    raw: true,
    defval: '',
    blankrows: false,
  });

  // Remove completely blank rows (including whitespace-only rows)
  const nonEmptyRows = rawMatrix.filter(
    (row) => Array.isArray(row) && row.some((cell) => !isCellEmpty(cell))
  );

  if (nonEmptyRows.length === 0) {
    return { isEmpty: true, columns: [], rows: [], duplicateColumns: [] };
  }

  const headerRow = nonEmptyRows[0];
  const dataRows = nonEmptyRows.slice(1);

  // Find rightmost non-empty column index across header and data rows
  let maxColIndex = -1;
  for (const row of nonEmptyRows) {
    for (let c = row.length - 1; c >= 0; c -= 1) {
      if (!isCellEmpty(row[c])) {
        if (c > maxColIndex) maxColIndex = c;
        break;
      }
    }
  }

  if (maxColIndex < 0) {
    return { isEmpty: true, columns: [], rows: [], duplicateColumns: [] };
  }

  const rawHeaders = [];
  for (let c = 0; c <= maxColIndex; c += 1) {
    rawHeaders.push(c < headerRow.length ? headerRow[c] : '');
  }

  const { columns, duplicateColumns } = makeUniqueHeaders(rawHeaders);

  const rows = dataRows.map((record, index) => {
    const normalized = { __rowId: index + 1 };
    for (let c = 0; c < columns.length; c += 1) {
      const colName = columns[c];
      const cell = c < record.length ? record[c] : '';
      normalized[colName] = normalizeCellValue(cell);
    }
    return normalized;
  });

  return {
    isEmpty: false,
    columns,
    rows,
    duplicateColumns,
  };
}

function normalizeTabularObjects(rawRecords) {
  if (!Array.isArray(rawRecords) || rawRecords.length === 0) {
    throw new Error('The file does not contain any data rows.');
  }

  const columnSet = [];
  const seen = new Set();
  for (const record of rawRecords) {
    if (!record || typeof record !== 'object' || Array.isArray(record)) {
      throw new Error('Malformed tabular data: every record must be an object with column fields.');
    }
    for (const key of Object.keys(record)) {
      if (!seen.has(key)) {
        seen.add(key);
        columnSet.push(key);
      }
    }
  }

  if (columnSet.length === 0) {
    throw new Error('No tabular columns could be detected in this file.');
  }

  const rows = rawRecords
    .filter((record) => columnSet.some((col) => !isCellEmpty(record[col])))
    .map((record, index) => {
      const normalized = { __rowId: index + 1 };
      for (const col of columnSet) {
        normalized[col] = normalizeCellValue(record[col]);
      }
      return normalized;
    });

  return { columns: columnSet, rows, duplicateColumns: [] };
}

function hasValidExcelMagicBytes(bytes, ext) {
  if (!bytes || bytes.length < 4) return false;

  if (ext === 'xlsx') {
    // OOXML XLSX is a ZIP archive starting with PK\x03\x04 (or empty/spanned PK)
    return bytes[0] === 0x50 && bytes[1] === 0x4b && (bytes[2] === 0x03 || bytes[2] === 0x05 || bytes[2] === 0x07);
  }

  if (ext === 'xls') {
    // Standard BIFF8 OLE2 compound file: D0 CF 11 E0 A1 B1 1A E1
    const isOle2 =
      bytes.length >= 8 &&
      bytes[0] === 0xd0 &&
      bytes[1] === 0xcf &&
      bytes[2] === 0x11 &&
      bytes[3] === 0xe0;
    if (isOle2) return true;

    // Legacy BIFF stream headers (09 08 / 09 04 / 09 02 / 09 00)
    const isBiff = bytes[0] === 0x09 && (bytes[1] === 0x08 || bytes[1] === 0x04 || bytes[1] === 0x02 || bytes[1] === 0x00);
    if (isBiff) return true;

    // XML Spreadsheet 2003 or HTML exported with .xls extension
    const headText = new TextDecoder('utf-8', { fatal: false })
      .decode(bytes.slice(0, 256))
      .replace(/^\uFEFF/, '')
      .trimStart()
      .toLowerCase();
    return headText.startsWith('<?xml') || headText.startsWith('<workbook') || headText.startsWith('<html') || headText.startsWith('<table');
  }

  return true;
}

/**
 * Read and inspect a file. For multi-sheet Excel workbooks with >1 non-empty sheets,
 * returns sheet metadata so the caller can let the user select a worksheet (or pick default).
 */
export async function inspectDatasetFile(file) {
  if (!file) {
    throw new Error('No file provided.');
  }

  if (file.size === 0) {
    throw new Error('The selected file is empty (0 bytes).');
  }

  const ext = file.name.split('.').pop()?.toLowerCase() || '';
  if (!SUPPORTED_EXTENSIONS.has(ext)) {
    throw new Error(`Unsupported file format ".${ext || 'unknown'}". Please upload a CSV, XLSX, or XLS file.`);
  }

  if (ext === 'json') {
    const text = await file.text();
    if (!text.trim()) {
      throw new Error('The selected JSON file is empty.');
    }

    let parsed;
    try {
      parsed = JSON.parse(text);
    } catch {
      throw new Error('Invalid JSON syntax. Please verify the file contains valid JSON.');
    }

    let rawRecords;
    if (Array.isArray(parsed)) {
      if (parsed.length === 0) {
        throw new Error('The JSON file contains an empty array with no data rows.');
      }
      rawRecords = parsed;
    } else if (parsed && typeof parsed === 'object') {
      const entries = Object.entries(parsed);
      if (entries.length === 0) {
        throw new Error('The JSON file contains an empty object with no data.');
      }
      const arrayEntry = entries.find(([, v]) => Array.isArray(v));
      if (arrayEntry) {
        if (arrayEntry[1].length === 0) {
          throw new Error(`The JSON "${arrayEntry[0]}" array is empty with no data rows.`);
        }
        rawRecords = arrayEntry[1];
      } else {
        rawRecords = [parsed];
      }
    } else {
      throw new Error('JSON must contain an array of row objects or a non-empty object.');
    }

    const { columns, rows, duplicateColumns } = normalizeTabularObjects(rawRecords);
    return {
      needsSheetSelection: false,
      buildDataset: ({ previousRowCount = null } = {}) =>
        buildDatasetModel({
          id: `upload-${Date.now()}`,
          filename: file.name,
          displayFileName: file.name,
          fileSizeBytes: file.size,
          uploadedAt: new Date(),
          dataSource: 'Manual Upload',
          duplicateColumns,
          columns,
          rows,
          isDefault: false,
          previousRowCount,
        }),
    };
  }

  const buffer = await file.arrayBuffer();
  if (!buffer || buffer.byteLength === 0) {
    throw new Error('The selected file is empty.');
  }

  const bytes = new Uint8Array(buffer);

  if (ext === 'csv') {
    const isBinarySignature =
      (bytes.length >= 2 && bytes[0] === 0x50 && bytes[1] === 0x4b) ||
      (bytes.length >= 4 && bytes[0] === 0xd0 && bytes[1] === 0xcf && bytes[2] === 0x11 && bytes[3] === 0xe0);
    if (isBinarySignature || bytes.includes(0x00)) {
      throw new Error('The selected CSV file appears to be binary or corrupted.');
    }

    const csvText = new TextDecoder('utf-8').decode(bytes).replace(/^\uFEFF/, '');
    if (!csvText.trim()) {
      throw new Error('The selected CSV file is empty.');
    }

    let workbook;
    try {
      workbook = XLSX.read(csvText, { type: 'string', raw: true });
    } catch {
      throw new Error('Unable to read the CSV file. Please verify its formatting.');
    }

    const firstSheetName = workbook.SheetNames?.[0];
    if (!firstSheetName) {
      throw new Error('The CSV file contains no readable data.');
    }

    const parsedSheet = extractSheetMatrix(workbook.Sheets[firstSheetName]);
    if (parsedSheet.isEmpty) {
      throw new Error('The CSV file contains no readable columns or data.');
    }

    return {
      needsSheetSelection: false,
      buildDataset: ({ previousRowCount = null } = {}) =>
        buildDatasetModel({
          id: `upload-${Date.now()}`,
          filename: file.name,
          displayFileName: file.name,
          fileSizeBytes: file.size,
          uploadedAt: new Date(),
          dataSource: 'Manual Upload',
          worksheetName: null,
          duplicateColumns: parsedSheet.duplicateColumns,
          columns: parsedSheet.columns,
          rows: parsedSheet.rows,
          isDefault: false,
          previousRowCount,
        }),
    };
  }

  // Excel (.xlsx / .xls)
  if (!hasValidExcelMagicBytes(bytes, ext)) {
    throw new Error(`Unable to read "${file.name}". The file appears to be corrupted or is not a valid .${ext} workbook.`);
  }

  let workbook;
  try {
    workbook = XLSX.read(buffer, { type: 'array', cellDates: true, dateNF: 'yyyy-mm-dd' });
  } catch {
    throw new Error(`Unable to read the Excel workbook "${file.name}". The file may be corrupted or password-protected.`);
  }

  const sheetNames = Array.isArray(workbook?.SheetNames) ? workbook.SheetNames : [];
  if (sheetNames.length === 0) {
    throw new Error('The workbook contains no worksheets.');
  }

  const sheetEntries = sheetNames.map((name) => {
    const parsed = extractSheetMatrix(workbook.Sheets[name]);
    return {
      name,
      isEmpty: parsed.isEmpty,
      rowCount: parsed.rows.length,
      colCount: parsed.columns.length,
      parsed,
    };
  });

  const nonEmptySheets = sheetEntries.filter((s) => !s.isEmpty);
  if (nonEmptySheets.length === 0) {
    throw new Error('All worksheets in this workbook are empty.');
  }

  const defaultSheet = nonEmptySheets[0];

  const buildForSheet = (selectedSheetName, { previousRowCount = null } = {}) => {
    const targetName = selectedSheetName || defaultSheet.name;
    const entry = sheetEntries.find((s) => s.name === targetName);
    if (!entry) {
      throw new Error(`Worksheet "${targetName}" was not found in the workbook.`);
    }
    if (entry.isEmpty) {
      throw new Error(`Worksheet "${targetName}" is empty.`);
    }

    return buildDatasetModel({
      id: `upload-${Date.now()}`,
      filename: file.name,
      displayFileName: file.name,
      fileSizeBytes: file.size,
      uploadedAt: new Date(),
      dataSource: 'Manual Upload',
      worksheetName: entry.name,
      availableSheets: sheetEntries.map(({ name, isEmpty, rowCount, colCount }) => ({
        name,
        isEmpty,
        rowCount,
        colCount,
      })),
      duplicateColumns: entry.parsed.duplicateColumns,
      columns: entry.parsed.columns,
      rows: entry.parsed.rows,
      isDefault: false,
      previousRowCount,
    });
  };

  return {
    needsSheetSelection: nonEmptySheets.length > 1,
    fileName: file.name,
    fileSize: formatFileSize(file.size),
    fileType: getFileTypeInfo(file.name).shortLabel,
    defaultSheetName: defaultSheet.name,
    sheets: sheetEntries.map(({ name, isEmpty, rowCount, colCount }) => ({
      name,
      isEmpty,
      rowCount,
      colCount,
      isDefault: name === defaultSheet.name,
    })),
    buildDataset: (opts = {}) => buildForSheet(opts.sheetName, opts),
  };
}

/**
 * Parse a user-uploaded CSV, XLSX, XLS, or JSON File into a normalized dataset model.
 * For multi-sheet Excel workbooks without an explicit sheetName, uses the first non-empty worksheet.
 */
export async function parseDatasetFile(file, { sheetName = null, previousRowCount = null } = {}) {
  const inspected = await inspectDatasetFile(file);
  return inspected.buildDataset({ sheetName, previousRowCount });
}

function escapeCsvCell(value) {
  const str = String(value ?? '');
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

/**
 * Serialize dataset rows and columns into CSV (or JSON) content while preserving headers and values.
 */
export function serializeDatasetForExport(dataset) {
  if (!dataset || !Array.isArray(dataset.rows) || !Array.isArray(dataset.columns)) {
    throw new Error('No dataset available to export.');
  }

  const baseName = (dataset.filename || 'dataset').replace(/\.[^.]+$/, '');

  if (dataset.exportFormat === 'json') {
    const cleanRows = dataset.rows.map((row) => {
      const obj = {};
      for (const col of dataset.columns) {
        obj[col] = row[col] ?? '';
      }
      return obj;
    });
    return {
      content: JSON.stringify(cleanRows, null, 2),
      mimeType: 'application/json;charset=utf-8;',
      filename: `${baseName}.json`,
    };
  }

  const headerLine = dataset.columns.map(escapeCsvCell).join(',');
  const bodyLines = dataset.rows.map((row) =>
    dataset.columns.map((col) => escapeCsvCell(row[col])).join(',')
  );
  return {
    content: [headerLine, ...bodyLines].join('\r\n'),
    mimeType: 'text/csv;charset=utf-8;',
    filename: `${baseName}.csv`,
  };
}

function triggerBlobDownload(content, mimeType, filename) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/**
 * Export the currently loaded dataset rows and columns as a downloadable CSV (or JSON) file.
 */
export function exportDatasetToFile(dataset) {
  if (!dataset || !dataset.rows || !dataset.columns) return;

  const { content, mimeType, filename } = serializeDatasetForExport(dataset);
  triggerBlobDownload(content, mimeType, filename);
}

/**
 * Serialize a structured CSV report containing file metadata, statistics, column summaries, and rows.
 */
export function serializeDatasetReport(dataset, rowsOverride = null) {
  if (!dataset || !Array.isArray(dataset.rows) || !Array.isArray(dataset.columns)) {
    throw new Error('No dataset available to generate a report.');
  }

  const rowsToUse = Array.isArray(rowsOverride) ? rowsOverride : dataset.rows;
  const analytics = analyzeDataset(dataset, rowsToUse);
  const displayName =
    dataset.fileMetadata?.fileName ||
    dataset.fileInfo?.metadata?.find((m) => m.label === 'File Name')?.value ||
    dataset.filename ||
    'dataset';
  const baseName = displayName
    .replace(/\.[^.]+$/, '')
    .trim()
    .replace(/\s+/g, '_');

  const lines = [];
  const pushRow = (cells) => lines.push(cells.map(escapeCsvCell).join(','));

  pushRow(['Stechgrow Dataset Report']);
  pushRow(['Dataset Title', dataset.filename]);
  pushRow(['Summary', dataset.subtitle]);
  pushRow(['Status', dataset.status]);
  pushRow(['Generated At', formatUploadTimestamp(new Date())]);
  lines.push('');

  pushRow(['File Information']);
  for (const item of dataset.fileInfo?.metadata || []) {
    pushRow([item.label, item.value]);
  }
  lines.push('');

  pushRow(['Dataset Statistics']);
  pushRow(['Metric', 'Value', 'Supporting Detail', 'Indicator']);
  pushRow([
    'Total Rows',
    dataset.stats?.rows?.value ?? String(analytics.totalRows),
    dataset.stats?.rows?.supportingText ?? '',
    dataset.stats?.rows?.change ?? dataset.stats?.rows?.additionalValue ?? '',
  ]);
  pushRow([
    'Total Columns',
    dataset.stats?.columns?.value ?? String(analytics.totalColumns),
    dataset.stats?.columns?.supportingText ?? '',
    dataset.stats?.columns?.additionalValue ?? dataset.stats?.columns?.change ?? '',
  ]);
  pushRow([
    'File Size',
    dataset.stats?.fileSize?.value ?? '',
    dataset.stats?.fileSize?.supportingText ?? '',
    dataset.stats?.fileSize?.additionalValue ?? '',
  ]);
  pushRow([
    'Data Quality',
    dataset.stats?.quality?.value ?? analytics.completenessText,
    dataset.stats?.quality?.supportingText ?? analytics.qualityLabel,
    dataset.stats?.quality?.change ?? '',
  ]);
  pushRow([
    'Non-Empty Cells',
    String(analytics.nonEmptyCells),
    `Out of ${analytics.totalCells} data cells`,
    analytics.completenessText,
  ]);
  pushRow([
    'Missing Cells',
    String(analytics.missingCells),
    'Empty, null, or whitespace cells',
    '',
  ]);
  pushRow([
    'Duplicate Rows',
    String(analytics.duplicateRowCount),
    'Exact duplicate records',
    '',
  ]);
  if (dataset.statistics?.duplicateColumns?.length > 0) {
    pushRow([
      'Duplicate Headers Renamed',
      dataset.statistics.duplicateColumns.join('; '),
      'Disambiguated automatically',
      '',
    ]);
  }
  lines.push('');

  pushRow(['Column Profile', `(${analytics.totalRows} loaded rows analyzed)`]);
  pushRow([
    'Column',
    'Type',
    'Non-Empty Rows',
    'Missing Rows',
    'Completeness',
    'Unique Values',
    'Numeric Count',
    'Sum',
    'Average',
    'Median',
    'Min',
    'Max',
    'Earliest Date',
    'Latest Date',
    'Top Value',
  ]);
  for (const col of analytics.columnProfiles) {
    pushRow([
      col.name,
      col.type,
      col.filledCount,
      col.missingCount,
      col.completenessText,
      col.uniqueCount,
      col.numericSummary?.count ?? '',
      col.numericSummary?.formattedSum ?? '',
      col.numericSummary?.formattedAvg ?? '',
      col.numericSummary?.formattedMedian ?? '',
      col.numericSummary?.formattedMin ?? '',
      col.numericSummary?.formattedMax ?? '',
      col.dateSummary?.earliest ?? '',
      col.dateSummary?.latest ?? '',
      col.mostFrequent ? `${col.mostFrequent.value} (${col.mostFrequent.count})` : '',
    ]);
  }
  lines.push('');

  pushRow(['Dataset Records']);
  pushRow(['Row #', ...dataset.columns]);
  rowsToUse.forEach((row, index) => {
    pushRow([
      row.__rowId ?? index + 1,
      ...dataset.columns.map((col) => row[col] ?? ''),
    ]);
  });

  return {
    content: lines.join('\r\n'),
    mimeType: 'text/csv;charset=utf-8;',
    filename: `${baseName || 'Dataset'}_Report.csv`,
  };
}

/**
 * Download a structured CSV report for the active dataset.
 */
export function downloadDatasetReport(dataset, rowsOverride = null) {
  if (!dataset || !dataset.rows || !dataset.columns) return null;

  const { content, mimeType, filename } = serializeDatasetReport(dataset, rowsOverride);
  triggerBlobDownload(content, mimeType, filename);
  return filename;
}
