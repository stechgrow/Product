const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const MONTH_LOOKUP = {
  jan: 1, january: 1,
  feb: 2, february: 2,
  mar: 3, march: 3,
  apr: 4, april: 4,
  may: 5,
  jun: 6, june: 6,
  jul: 7, july: 7,
  aug: 8, august: 8,
  sep: 9, sept: 9, september: 9,
  oct: 10, october: 10,
  nov: 11, november: 11,
  dec: 12, december: 12,
};

/**
 * Determine whether a cell value should be treated as missing/empty.
 * Numeric 0 and boolean false are valid non-empty values.
 */
export function isCellEmpty(val) {
  if (val === null || val === undefined) return true;
  if (typeof val === 'number' || typeof val === 'boolean') return false;
  return String(val).trim() === '';
}

function daysInMonth(year, month) {
  return new Date(Date.UTC(year, month, 0)).getUTCDate();
}

function buildDateResult(year, month, day) {
  if (year < 1000 || year > 9999 || month < 1 || month > 12) return null;
  const maxDay = daysInMonth(year, month);
  if (day < 1 || day > maxDay) return null;
  const mm = String(month).padStart(2, '0');
  const dd = String(day).padStart(2, '0');
  return {
    iso: `${year}-${mm}-${dd}`,
    monthKey: `${year}-${mm}`,
    monthLabel: `${MONTH_NAMES[month - 1]} ${year}`,
    timestamp: Date.UTC(year, month - 1, day),
  };
}

/**
 * Strictly parse a date string or Date instance without silent calendar rollover.
 * Returns null for invalid dates or plain numeric values.
 */
export function parseDateValue(raw, preferDayFirst = false) {
  if (raw === null || raw === undefined || typeof raw === 'number' || typeof raw === 'boolean') {
    return null;
  }

  if (raw instanceof Date) {
    if (Number.isNaN(raw.getTime())) return null;
    const adjusted = new Date(raw.getTime() + 1000);
    return buildDateResult(
      adjusted.getFullYear(),
      adjusted.getMonth() + 1,
      adjusted.getDate()
    );
  }

  if (typeof raw !== 'string') return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;
  if (/^[-+]?\d+(\.\d+)?$/.test(trimmed)) return null;

  // YYYY-MM-DD or YYYY/MM/DD (with optional time component)
  const isoMatch = trimmed.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:[T\s].*)?$/);
  if (isoMatch) {
    return buildDateResult(Number(isoMatch[1]), Number(isoMatch[2]), Number(isoMatch[3]));
  }

  // DD/MM/YYYY or MM/DD/YYYY or DD-MM-YYYY
  const slashMatch = trimmed.match(/^(\d{1,2})[-/](\d{1,2})[-/](\d{4})(?:\s.*)?$/);
  if (slashMatch) {
    const a = Number(slashMatch[1]);
    const b = Number(slashMatch[2]);
    const year = Number(slashMatch[3]);
    if (a > 12) {
      return buildDateResult(year, b, a);
    }
    if (b > 12) {
      return buildDateResult(year, a, b);
    }
    return preferDayFirst
      ? buildDateResult(year, b, a)
      : buildDateResult(year, a, b);
  }

  // DD Mon YYYY or DD-Mon-YYYY
  const dmyTextMatch = trimmed.match(/^(\d{1,2})[\s-]+([A-Za-z]+)[\s,-]+(\d{4})(?:\s.*)?$/);
  if (dmyTextMatch) {
    const month = MONTH_LOOKUP[dmyTextMatch[2].toLowerCase()];
    if (month) {
      return buildDateResult(Number(dmyTextMatch[3]), month, Number(dmyTextMatch[1]));
    }
  }

  // Mon DD, YYYY
  const mdyTextMatch = trimmed.match(/^([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})(?:\s.*)?$/);
  if (mdyTextMatch) {
    const month = MONTH_LOOKUP[mdyTextMatch[1].toLowerCase()];
    if (month) {
      return buildDateResult(Number(mdyTextMatch[3]), month, Number(mdyTextMatch[2]));
    }
  }

  return null;
}

/**
 * Parse boolean values strictly from booleans or "true"/"false" strings.
 */
export function parseBooleanValue(raw) {
  if (typeof raw === 'boolean') return raw;
  if (typeof raw !== 'string') return null;
  const lower = raw.trim().toLowerCase();
  if (lower === 'true') return true;
  if (lower === 'false') return false;
  return null;
}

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
  // Reject date-like strings
  if (/^\d{4}[-/]\d{1,2}[-/]\d{1,2}/.test(trimmed)) return null;
  if (/^\d{1,2}[-/]\d{1,2}[-/]\d{4}/.test(trimmed)) return null;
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

function computeMedian(values) {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  if (sorted.length % 2 === 1) return sorted[mid];
  return (sorted[mid - 1] + sorted[mid]) / 2;
}

function detectColumnDayFirstPreference(values) {
  for (const val of values) {
    if (typeof val !== 'string') continue;
    const match = val.trim().match(/^(\d{1,2})[-/](\d{1,2})[-/](\d{4})/);
    if (match) {
      const first = Number(match[1]);
      const second = Number(match[2]);
      if (first > 12 && second <= 12) return true;
      if (second > 12 && first <= 12) return false;
    }
  }
  return false;
}

/**
 * Map completeness percentage to standard quality tier label.
 */
export function getQualityTier(completeness) {
  if (!Number.isFinite(completeness) || completeness < 75) {
    return { label: 'Needs Cleaning', color: '#EF4444' };
  }
  if (completeness < 90) {
    return { label: 'Fair Quality', color: '#F59E0B' };
  }
  return { label: 'Good Quality', color: '#00CE55' };
}

/**
 * Compute dataset-level health and per-column completeness, type, numeric summaries,
 * date ranges, and categorical distributions strictly from the provided dataset.
 */
export function analyzeDataset(dataset, rowsOverride = null) {
  const columns = Array.isArray(dataset?.columns) ? dataset.columns : [];
  const rows = Array.isArray(rowsOverride)
    ? rowsOverride
    : Array.isArray(dataset?.rows)
      ? dataset.rows
      : [];

  const totalRows = rows.length;
  const totalColumns = columns.length;
  const totalCells = totalRows * totalColumns;
  let nonEmptyCells = 0;

  // Count duplicate rows across all columns (ignoring __rowId)
  let duplicateRowCount = 0;
  if (totalRows > 1 && totalColumns > 0) {
    const seenRowKeys = new Set();
    for (const row of rows) {
      const key = JSON.stringify(
        columns.map((col) => {
          const val = row[col];
          if (isCellEmpty(val)) return '';
          if (typeof val === 'number' || typeof val === 'boolean') return val;
          return String(val).trim();
        })
      );
      if (seenRowKeys.has(key)) {
        duplicateRowCount += 1;
      } else {
        seenRowKeys.add(key);
      }
    }
  }

  const columnProfiles = columns.map((col) => {
    const nonEmptyValues = [];
    const uniqueSet = new Set();
    const numericValues = [];
    const booleanValues = [];
    const freqMap = new Map();

    for (const row of rows) {
      const val = row[col];
      if (!isCellEmpty(val)) {
        nonEmptyCells += 1;
        nonEmptyValues.push(val);
        const keyStr = typeof val === 'boolean' ? String(val) : String(val).trim();
        uniqueSet.add(keyStr);
        freqMap.set(keyStr, (freqMap.get(keyStr) || 0) + 1);

        const parsedNum = parseNumericValue(val);
        if (parsedNum !== null) {
          numericValues.push(parsedNum);
        }

        const parsedBool = parseBooleanValue(val);
        if (parsedBool !== null) {
          booleanValues.push(parsedBool);
        }
      }
    }

    const filledCount = nonEmptyValues.length;
    const missingCount = Math.max(0, totalRows - filledCount);
    const completeness = totalRows > 0 ? (filledCount / totalRows) * 100 : 0;

    const preferDayFirst = detectColumnDayFirstPreference(nonEmptyValues);
    const parsedDates = [];
    for (const val of nonEmptyValues) {
      const d = parseDateValue(val, preferDayFirst);
      if (d) parsedDates.push(d);
    }

    const isBoolean = filledCount > 0 && booleanValues.length === filledCount;
    const isStrictNumeric = !isBoolean && filledCount > 0 && numericValues.length === filledCount;
    const isMixedNumeric =
      !isBoolean &&
      !isStrictNumeric &&
      filledCount > 0 &&
      numericValues.length > 0 &&
      numericValues.length / filledCount >= 0.8;
    const isStrictDate = !isBoolean && !isStrictNumeric && filledCount > 0 && parsedDates.length === filledCount;
    const isMixedDate =
      !isBoolean &&
      !isStrictNumeric &&
      !isMixedNumeric &&
      !isStrictDate &&
      filledCount > 0 &&
      parsedDates.length > 0 &&
      parsedDates.length / filledCount >= 0.8;

    let type = 'Text';
    let invalidTypeCount = 0;

    if (filledCount === 0) {
      type = 'Empty';
    } else if (isBoolean) {
      type = 'Boolean';
    } else if (isStrictNumeric) {
      type = 'Numeric';
    } else if (isMixedNumeric) {
      type = 'Numeric (Mixed)';
      invalidTypeCount = filledCount - numericValues.length;
    } else if (isStrictDate) {
      type = 'Date';
    } else if (isMixedDate) {
      type = 'Date (Mixed)';
      invalidTypeCount = filledCount - parsedDates.length;
    } else {
      let totalLen = 0;
      for (const v of nonEmptyValues) {
        totalLen += String(v).trim().length;
      }
      const avgLen = totalLen / filledCount;
      const isCategorical =
        avgLen <= 60 &&
        (uniqueSet.size <= 20 || (filledCount >= 10 && uniqueSet.size / filledCount <= 0.5));
      type = isCategorical ? 'Categorical' : 'Text';
    }

    const hasNumericSummary = (isStrictNumeric || isMixedNumeric) && numericValues.length > 0;
    const currencyPrefix = hasNumericSummary ? detectCurrencyPrefix(nonEmptyValues) : '';

    let numericSummary = null;
    if (hasNumericSummary) {
      let sum = 0;
      let min = numericValues[0];
      let max = numericValues[0];
      for (const n of numericValues) {
        sum += n;
        if (n < min) min = n;
        if (n > max) max = n;
      }
      const avg = sum / numericValues.length;
      const median = computeMedian(numericValues);
      numericSummary = {
        count: numericValues.length,
        invalidCount: invalidTypeCount,
        sum,
        avg,
        median,
        min,
        max,
        prefix: currencyPrefix,
        formattedSum: formatAggregateNumber(sum, currencyPrefix),
        formattedAvg: formatAggregateNumber(avg, currencyPrefix),
        formattedMedian: formatAggregateNumber(median, currencyPrefix),
        formattedMin: formatAggregateNumber(min, currencyPrefix),
        formattedMax: formatAggregateNumber(max, currencyPrefix),
      };
    }

    let dateSummary = null;
    if ((isStrictDate || isMixedDate) && parsedDates.length > 0) {
      let earliest = parsedDates[0];
      let latest = parsedDates[0];
      const monthCounts = new Map();

      for (const d of parsedDates) {
        if (d.timestamp < earliest.timestamp) earliest = d;
        if (d.timestamp > latest.timestamp) latest = d;
        const existing = monthCounts.get(d.monthKey);
        if (existing) {
          existing.count += 1;
        } else {
          monthCounts.set(d.monthKey, {
            period: d.monthKey,
            label: d.monthLabel,
            count: 1,
          });
        }
      }

      const groupedByMonth = Array.from(monthCounts.values())
        .sort((a, b) => a.period.localeCompare(b.period))
        .map((item) => ({
          ...item,
          percent: parsedDates.length > 0 ? (item.count / parsedDates.length) * 100 : 0,
        }));

      dateSummary = {
        count: parsedDates.length,
        invalidCount: invalidTypeCount,
        earliest: earliest.iso,
        latest: latest.iso,
        groupedByMonth,
      };
    }

    const sortedFreq = Array.from(freqMap.entries()).sort((a, b) => b[1] - a[1]);
    const topValues = sortedFreq.slice(0, 6).map(([value, count]) => ({
      value,
      count,
      percent: filledCount > 0 ? (count / filledCount) * 100 : 0,
    }));
    const mostFrequent = topValues[0] || null;

    return {
      name: col,
      type,
      filledCount,
      missingCount,
      invalidTypeCount,
      completeness,
      completenessText: `${completeness.toFixed(1)}%`,
      uniqueCount: uniqueSet.size,
      numericSummary,
      dateSummary,
      mostFrequent,
      topValues,
    };
  });

  const missingCells = Math.max(0, totalCells - nonEmptyCells);
  const completeness = totalCells > 0 ? (nonEmptyCells / totalCells) * 100 : 0;
  const qualityTier = getQualityTier(completeness);

  const numericColumns = columnProfiles.filter((p) => p.numericSummary !== null);
  const dateColumns = columnProfiles.filter((p) => p.dateSummary !== null);
  const categoricalColumns = columnProfiles.filter(
    (p) =>
      p.numericSummary === null &&
      p.dateSummary === null &&
      p.uniqueCount > 0 &&
      (p.type === 'Categorical' || p.type === 'Boolean' || p.uniqueCount <= Math.max(12, totalRows))
  );

  // Pick up to 3 informative categorical/boolean columns (preferring columns with repeated categories)
  const breakdownColumns = [...categoricalColumns]
    .sort((a, b) => {
      const aRepeat = a.uniqueCount < a.filledCount ? 0 : 1;
      const bRepeat = b.uniqueCount < b.filledCount ? 0 : 1;
      if (aRepeat !== bRepeat) return aRepeat - bRepeat;
      return a.uniqueCount - b.uniqueCount;
    })
    .slice(0, 3);

  return {
    totalRows,
    totalColumns,
    totalCells,
    nonEmptyCells,
    missingCells,
    completeness,
    completenessText: `${completeness.toFixed(1)}%`,
    qualityLabel: qualityTier.label,
    qualityColor: qualityTier.color,
    duplicateRowCount,
    columnProfiles,
    numericColumns,
    dateColumns,
    categoricalColumns,
    breakdownColumns,
  };
}
