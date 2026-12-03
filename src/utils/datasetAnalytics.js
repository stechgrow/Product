/**
 * Parse numeric values from numbers or formatted currency/numeric strings (e.g. "₹25,000").
 * Returns null if the value is not strictly numeric.
 */
export function parseNumericValue(raw) {
  if (typeof raw === 'number') {
    return Number.isFinite(raw) ? raw : null;
  }
  if (typeof raw !== 'string') return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;
  // Reject ISO-like dates (e.g. 2024-01-01)
  if (/^\d{4}-\d{2}-\d{2}/.test(trimmed)) return null;
  const cleaned = trimmed.replace(/[₹$€£,\s]/g, '');
  if (!/^[-+]?\d+(\.\d+)?$/.test(cleaned)) return null;
  const num = Number(cleaned);
  return Number.isFinite(num) ? num : null;
}

/**
 * Detect currency symbol prefix from sample formatted values if present.
 */
function detectCurrencyPrefix(values) {
  for (const val of values) {
    if (typeof val === 'string') {
      const match = val.trim().match(/^([₹$€£])/);
      if (match) return match[1];
    }
  }
  return '';
}

/**
 * Format a numeric aggregate matching currency prefix if the source column uses one.
 */
export function formatAggregateNumber(num, prefix = '') {
  if (!Number.isFinite(num)) return '—';
  const isWhole = Math.abs(num - Math.round(num)) < 1e-9;
  const formatted = isWhole
    ? Math.round(num).toLocaleString()
    : num.toLocaleString(undefined, { maximumFractionDigits: 2 });
  return `${prefix}${formatted}`;
}

/**
 * Compute per-column completeness, type, numeric summaries, and categorical distributions
 * strictly from the provided dataset rows and columns.
 */
export function analyzeDataset(dataset, rowsOverride = null) {
  const columns = Array.isArray(dataset?.columns) ? dataset.columns : [];
  const rows = Array.isArray(rowsOverride)
    ? rowsOverride
    : Array.isArray(dataset?.rows)
      ? dataset.rows
      : [];

  const totalRows = rows.length;

  const columnProfiles = columns.map((col) => {
    const nonEmptyValues = [];
    const uniqueSet = new Set();
    const numericValues = [];
    const freqMap = new Map();

    for (const row of rows) {
      const val = row[col];
      const strVal = val === null || val === undefined ? '' : String(val).trim();
      if (strVal !== '') {
        nonEmptyValues.push(val);
        uniqueSet.add(strVal);
        freqMap.set(strVal, (freqMap.get(strVal) || 0) + 1);
        const parsed = parseNumericValue(val);
        if (parsed !== null) {
          numericValues.push(parsed);
        }
      }
    }

    const filledCount = nonEmptyValues.length;
    const missingCount = Math.max(0, totalRows - filledCount);
    const completeness = totalRows > 0 ? (filledCount / totalRows) * 100 : 0;
    const isNumeric = filledCount > 0 && numericValues.length === filledCount;
    const currencyPrefix = isNumeric ? detectCurrencyPrefix(nonEmptyValues) : '';

    let numericSummary = null;
    if (isNumeric && numericValues.length > 0) {
      let sum = 0;
      let min = numericValues[0];
      let max = numericValues[0];
      for (const n of numericValues) {
        sum += n;
        if (n < min) min = n;
        if (n > max) max = n;
      }
      numericSummary = {
        sum,
        avg: sum / numericValues.length,
        min,
        max,
        prefix: currencyPrefix,
        formattedSum: formatAggregateNumber(sum, currencyPrefix),
        formattedAvg: formatAggregateNumber(sum / numericValues.length, currencyPrefix),
        formattedMin: formatAggregateNumber(min, currencyPrefix),
        formattedMax: formatAggregateNumber(max, currencyPrefix),
      };
    }

    const topValues = Array.from(freqMap.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, 6)
      .map(([value, count]) => ({
        value,
        count,
        percent: totalRows > 0 ? (count / totalRows) * 100 : 0,
      }));

    return {
      name: col,
      type: isNumeric ? 'Numeric' : 'Text / Category',
      filledCount,
      missingCount,
      completeness,
      completenessText: `${completeness.toFixed(1)}%`,
      uniqueCount: uniqueSet.size,
      numericSummary,
      topValues,
    };
  });

  const numericColumns = columnProfiles.filter((p) => p.numericSummary !== null);
  const categoricalColumns = columnProfiles.filter(
    (p) => p.numericSummary === null && p.uniqueCount > 0 && p.uniqueCount <= Math.max(12, totalRows)
  );

  // Pick up to 2 informative categorical columns (preferring columns with repeated values)
  const breakdownColumns = [...categoricalColumns]
    .sort((a, b) => {
      const aRepeat = a.uniqueCount < totalRows ? 0 : 1;
      const bRepeat = b.uniqueCount < totalRows ? 0 : 1;
      if (aRepeat !== bRepeat) return aRepeat - bRepeat;
      return a.uniqueCount - b.uniqueCount;
    })
    .slice(0, 2);

  return {
    totalRows,
    totalColumns: columns.length,
    columnProfiles,
    numericColumns,
    breakdownColumns,
  };
}
