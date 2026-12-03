import * as XLSX from 'xlsx';
import { analyzeDataset } from './datasetAnalytics';

const SUPPORTED_EXTENSIONS = new Set(['csv', 'xlsx', 'xls', 'json']);

/**
 * Format byte size into a human-readable string.
 */
export function formatFileSize(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
}

/**
 * Format a Date instance matching the Figma screen style ("19 Feb 2025, 10:24 AM").
 */
export function formatUploadTimestamp(date = new Date()) {
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const day = date.getDate();
  const month = months[date.getMonth()];
  const year = date.getFullYear();
  let hours = date.getHours();
  const minutes = String(date.getMinutes()).padStart(2, '0');
  const ampm = hours >= 12 ? 'PM' : 'AM';
  hours = hours % 12 || 12;
  return `${day} ${month} ${year}, ${hours}:${minutes} ${ampm}`;
}

/**
 * Derive file type metadata from a standard dataset filename extension.
 */
export function getFileTypeInfo(filename = '') {
  const ext = filename.split('.').pop()?.toLowerCase() || '';
  switch (ext) {
    case 'xlsx':
      return { ext, label: 'Excel File', shortLabel: 'Excel (.xlsx)', exportFormat: 'csv' };
    case 'xls':
      return { ext, label: 'Excel File', shortLabel: 'Excel (.xls)', exportFormat: 'csv' };
    case 'csv':
      return { ext, label: 'CSV File', shortLabel: 'CSV (.csv)', exportFormat: 'csv' };
    case 'json':
      return { ext, label: 'JSON File', shortLabel: 'JSON (.json)', exportFormat: 'json' };
    default:
      return { ext, label: 'Data File', shortLabel: ext ? ext.toUpperCase() : 'Unknown', exportFormat: 'csv' };
  }
}

/**
 * Compute cell completeness percentage across all rows and columns.
 */
export function computeDataQuality(rows, columns) {
  if (!rows.length || !columns.length) {
    return { percent: '0.0%', label: 'No Data' };
  }
  const totalCells = rows.length * columns.length;
  let filledCells = 0;
  for (const row of rows) {
    for (const col of columns) {
      const val = row[col];
      if (val !== null && val !== undefined && String(val).trim() !== '') {
        filledCells += 1;
      }
    }
  }
  const pct = (filledCells / totalCells) * 100;
  const label = pct >= 90 ? 'Good Quality' : pct >= 70 ? 'Fair Quality' : 'Needs Review';
  return { percent: `${pct.toFixed(1)}%`, label };
}

function normalizeCellValue(val) {
  if (val === null || val === undefined) return '';
  if (val instanceof Date) return val.toISOString().slice(0, 10);
  if (typeof val === 'object') return JSON.stringify(val);
  return val;
}

/**
 * Build a unified dataset model consumed by DatasetOverview, DataPreview, and FileInformation.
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
  columns,
  rows,
  isDefault = false,
  fileTypeOverride = null,
  overrideStats = null,
}) {
  const typeInfo = fileTypeOverride || getFileTypeInfo(filename);
  const sizeStr = fileSizeText || formatFileSize(fileSizeBytes);
  const resolvedDate = uploadedAt instanceof Date ? uploadedAt : new Date(uploadedAt ?? Date.now());
  const validDate = Number.isNaN(resolvedDate.getTime()) ? new Date() : resolvedDate;
  const uploadedStr = uploadedText || formatUploadTimestamp(validDate);
  const subtitle = `Uploaded on ${uploadedStr} | ${sizeStr} | ${typeInfo.label}`;
  const quality = computeDataQuality(rows, columns);

  const stats = overrideStats || {
    rows: {
      value: rows.length.toLocaleString(),
      supportingText: 'Loaded records',
      change: '100%',
      changeColor: '#00CE55',
    },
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
      changeColor: '#00CE55',
    },
  };

  return {
    id,
    filename,
    subtitle,
    status,
    isDefault,
    exportFormat: typeInfo.exportFormat,
    columns,
    rows,
    stats,
    fileInfo: {
      filename,
      subtitle,
      metadata: [
        { label: 'File Name', value: displayFileName || filename },
        { label: 'File Type', value: typeInfo.shortLabel },
        { label: 'Uploaded', value: uploadedStr },
        { label: 'Uploaded By', value: uploadedBy },
        { label: 'Data Source', value: dataSource },
        { label: 'Status', value: status, isStatus: true },
      ],
    },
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

  const rows = rawRecords.map((record, index) => {
    const normalized = { __rowId: index + 1 };
    for (const col of columnSet) {
      normalized[col] = normalizeCellValue(record[col]);
    }
    return normalized;
  });

  return { columns: columnSet, rows };
}

/**
 * Parse a user-uploaded CSV, XLSX, XLS, or JSON File into a normalized dataset model.
 */
export async function parseDatasetFile(file) {
  if (!file) {
    throw new Error('No file provided.');
  }

  if (file.size === 0) {
    throw new Error('The selected file is empty (0 bytes).');
  }

  const ext = file.name.split('.').pop()?.toLowerCase() || '';
  if (!SUPPORTED_EXTENSIONS.has(ext)) {
    throw new Error(`Unsupported file format ".${ext || 'unknown'}". Please upload a CSV, XLSX, XLS, or JSON file.`);
  }

  let rawRecords = [];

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
  } else {
    const buffer = await file.arrayBuffer();
    if (!buffer || buffer.byteLength === 0) {
      throw new Error('The selected file is empty.');
    }

    let workbook;
    try {
      if (ext === 'csv') {
        const csvText = new TextDecoder('utf-8').decode(buffer);
        if (!csvText.trim()) {
          throw new Error('EMPTY_CSV');
        }
        workbook = XLSX.read(csvText, { type: 'string', raw: true });
      } else {
        workbook = XLSX.read(buffer, { type: 'array', cellDates: true, dateNF: 'yyyy-mm-dd' });
      }
    } catch (err) {
      if (err?.message === 'EMPTY_CSV') {
        throw new Error('The selected CSV file is empty.');
      }
      throw new Error('Unable to read the spreadsheet file. Please verify it is a valid CSV, XLSX, or XLS file.');
    }

    const firstSheetName = workbook.SheetNames?.[0];
    if (!firstSheetName) {
      throw new Error('The workbook contains no worksheets.');
    }

    const sheet = workbook.Sheets[firstSheetName];
    if (!sheet || !sheet['!ref']) {
      throw new Error('The worksheet is empty.');
    }

    rawRecords = XLSX.utils.sheet_to_json(sheet, {
      defval: '',
      blankrows: false,
      raw: ext === 'csv',
      dateNF: 'yyyy-mm-dd',
    });

    if (!rawRecords || rawRecords.length === 0) {
      throw new Error('The worksheet contains no data rows.');
    }
  }

  const { columns, rows } = normalizeTabularObjects(rawRecords);

  return buildDatasetModel({
    id: `upload-${Date.now()}`,
    filename: file.name,
    displayFileName: file.name,
    fileSizeBytes: file.size,
    uploadedAt: new Date(),
    dataSource: 'Manual Upload',
    columns,
    rows,
    isDefault: false,
  });
}

function escapeCsvCell(value) {
  const str = String(value ?? '');
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

/**
 * Serialize dataset rows and columns into CSV or JSON content while preserving headers and values.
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
 * Export the currently loaded dataset rows and columns as a downloadable CSV or JSON file.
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
    dataset.stats?.quality?.value ?? '',
    dataset.stats?.quality?.supportingText ?? '',
    dataset.stats?.quality?.change ?? '',
  ]);
  lines.push('');

  pushRow(['Column Profile', `(${analytics.totalRows} loaded rows analyzed)`]);
  pushRow([
    'Column',
    'Type',
    'Non-Empty Rows',
    'Missing Rows',
    'Completeness',
    'Unique Values',
    'Sum',
    'Average',
    'Min',
    'Max',
  ]);
  for (const col of analytics.columnProfiles) {
    pushRow([
      col.name,
      col.type,
      col.filledCount,
      col.missingCount,
      col.completenessText,
      col.uniqueCount,
      col.numericSummary?.formattedSum ?? '',
      col.numericSummary?.formattedAvg ?? '',
      col.numericSummary?.formattedMin ?? '',
      col.numericSummary?.formattedMax ?? '',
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
