import { buildDatasetModel } from '../utils/datasetParser';

export const DEFAULT_COLUMNS = [
  'Date',
  'Product',
  'Category',
  'Region',
  'Sales',
  'Profit',
  'Units Sold',
];

export const DEFAULT_ROWS = [
  { __rowId: 1, Date: '2024-01-01', Product: 'Laptop', Category: 'Electronics', Region: 'North America', Sales: '₹25,000', Profit: '₹8,000', 'Units Sold': 5 },
  { __rowId: 2, Date: '2024-01-02', Product: 'Phones', Category: 'Electronics', Region: 'Europe', Sales: '₹18,000', Profit: '₹6,000', 'Units Sold': 4 },
  { __rowId: 3, Date: '2024-01-03', Product: 'Headphones', Category: 'Accessories', Region: 'Asia', Sales: '₹25,000', Profit: '₹2,100', 'Units Sold': 12 },
  { __rowId: 4, Date: '2024-01-04', Product: 'Tablet', Category: 'Electronics', Region: 'North America', Sales: '₹5,000', Profit: '₹7,000', 'Units Sold': 6 },
  { __rowId: 5, Date: '2024-01-05', Product: 'Monitor', Category: 'Electronics', Region: 'Europe', Sales: '₹22,000', Profit: '₹8,800', 'Units Sold': 3 },
  { __rowId: 6, Date: '2024-01-06', Product: 'Keyboard', Category: 'Accessories', Region: 'Asia', Sales: '₹5,000', Profit: '₹2,000', 'Units Sold': 10 },
  { __rowId: 7, Date: '2024-01-07', Product: 'Mouse', Category: 'Accessories', Region: 'North America', Sales: '₹4,000', Profit: '₹1,800', 'Units Sold': 15 },
  { __rowId: 8, Date: '2024-01-08', Product: 'Laptop', Category: 'Electronics', Region: 'Asia', Sales: '₹24,600', Profit: '₹8,000', 'Units Sold': 5 },
  { __rowId: 9, Date: '2024-01-09', Product: 'Phone', Category: 'Electronics', Region: 'North America', Sales: '₹17,000', Profit: '₹6,000', 'Units Sold': 4 },
];

/**
 * Initial default dataset matching the Figma 1920x1080 screen verbatim.
 */
export function createDefaultDataset() {
  return buildDatasetModel({
    id: 'default-design-team-record',
    filename: 'Stechgorw_Design Team_Monthly Record.exl',
    displayFileName: 'Sales_Data_2024.xlsx',
    fileSizeText: '12.4 MB',
    uploadedText: '19 Feb 2025, 10:24 AM',
    uploadedBy: 'You',
    dataSource: 'Manual Upload',
    status: 'Analyzed',
    columns: DEFAULT_COLUMNS,
    rows: DEFAULT_ROWS,
    isDefault: true,
    fileTypeOverride: {
      ext: 'xlsx',
      label: 'Excel File',
      shortLabel: 'Excel (.xlsx)',
      exportFormat: 'csv',
    },
    overrideStats: {
      rows: {
        value: '50,000',
        supportingText: 'vs previous file',
        change: '12.5%',
        changeColor: '#00CE55',
      },
      columns: {
        value: '18',
        supportingText: 'No Charge',
        additionalValue: 'N / A',
        additionalValueColor: '#5353F6',
      },
      fileSize: {
        value: '12.4 MB',
        supportingText: 'Excel (.xlsx)',
        additionalValue: 'N / A',
        additionalValueColor: '#5353F6',
      },
      quality: {
        value: '96.8%',
        supportingText: 'Good Quality',
        change: '2.3%',
        changeColor: '#00CE55',
      },
    },
  });
}

const SAMPLE_SALES_ROWS = [
  ...DEFAULT_ROWS,
  { __rowId: 10, Date: '2024-01-10', Product: 'Smartwatch', Category: 'Wearables', Region: 'Europe', Sales: '₹14,200', Profit: '₹4,500', 'Units Sold': 8 },
  { __rowId: 11, Date: '2024-01-11', Product: 'Webcam HD', Category: 'Accessories', Region: 'North America', Sales: '₹7,500', Profit: '₹2,600', 'Units Sold': 9 },
  { __rowId: 12, Date: '2024-01-12', Product: 'Docking Station', Category: 'Accessories', Region: 'Asia', Sales: '₹19,800', Profit: '₹6,400', 'Units Sold': 7 },
  { __rowId: 13, Date: '2024-01-13', Product: 'Tablet Pro', Category: 'Electronics', Region: 'Europe', Sales: '₹31,000', Profit: '₹9,500', 'Units Sold': 4 },
  { __rowId: 14, Date: '2024-01-14', Product: 'USB-C Hub', Category: 'Accessories', Region: 'North America', Sales: '₹6,200', Profit: '₹2,300', 'Units Sold': 14 },
  { __rowId: 15, Date: '2024-01-15', Product: 'Studio Mic', Category: 'Audio', Region: 'Asia', Sales: '₹16,400', Profit: '₹5,200', 'Units Sold': 6 },
];

const SAMPLE_CHURN_COLUMNS = [
  'Customer ID',
  'Account',
  'Segment',
  'Region',
  'Plan',
  'MRR',
  'Risk Level',
];

const SAMPLE_CHURN_ROWS = [
  { __rowId: 1, 'Customer ID': 'CUS-1001', Account: 'Apex Retail', Segment: 'Enterprise', Region: 'North America', Plan: 'Scale', MRR: '₹42,000', 'Risk Level': 'Low' },
  { __rowId: 2, 'Customer ID': 'CUS-1002', Account: 'Northstar Logistics', Segment: 'Mid-Market', Region: 'Europe', Plan: 'Growth', MRR: '₹18,500', 'Risk Level': 'Medium' },
  { __rowId: 3, 'Customer ID': 'CUS-1003', Account: 'Kiran Foods', Segment: 'SMB', Region: 'Asia', Plan: 'Starter', MRR: '₹6,400', 'Risk Level': 'High' },
  { __rowId: 4, 'Customer ID': 'CUS-1004', Account: 'Vanguard Health', Segment: 'Enterprise', Region: 'North America', Plan: 'Scale', MRR: '₹55,000', 'Risk Level': 'Low' },
  { __rowId: 5, 'Customer ID': 'CUS-1005', Account: 'Helios Energy', Segment: 'Mid-Market', Region: 'Europe', Plan: 'Growth', MRR: '₹22,000', 'Risk Level': 'Low' },
  { __rowId: 6, 'Customer ID': 'CUS-1006', Account: 'Zenith Media', Segment: 'SMB', Region: 'Asia', Plan: 'Starter', MRR: '₹8,100', 'Risk Level': 'High' },
  { __rowId: 7, 'Customer ID': 'CUS-1007', Account: 'BluePeak Finance', Segment: 'Enterprise', Region: 'North America', Plan: 'Scale', MRR: '₹61,000', 'Risk Level': 'Low' },
  { __rowId: 8, 'Customer ID': 'CUS-1008', Account: 'Saffron Apparel', Segment: 'Mid-Market', Region: 'Asia', Plan: 'Growth', MRR: '₹19,200', 'Risk Level': 'Medium' },
  { __rowId: 9, 'Customer ID': 'CUS-1009', Account: 'Alpine Tech', Segment: 'Enterprise', Region: 'Europe', Plan: 'Scale', MRR: '₹47,500', 'Risk Level': 'Low' },
  { __rowId: 10, 'Customer ID': 'CUS-1010', Account: 'Orbit Freight', Segment: 'SMB', Region: 'North America', Plan: 'Starter', MRR: '₹7,200', 'Risk Level': 'Medium' },
  { __rowId: 11, 'Customer ID': 'CUS-1011', Account: 'Delta Robotics', Segment: 'Enterprise', Region: 'Asia', Plan: 'Scale', MRR: '₹52,400', 'Risk Level': 'Low' },
  { __rowId: 12, 'Customer ID': 'CUS-1012', Account: 'Harbor Bio', Segment: 'Mid-Market', Region: 'Europe', Plan: 'Growth', MRR: '₹24,800', 'Risk Level': 'High' },
];

const SAMPLE_INVENTORY_COLUMNS = [
  'SKU',
  'Item Name',
  'Warehouse',
  'In Stock',
  'Reorder Point',
  'Unit Cost',
  'Status',
];

const SAMPLE_INVENTORY_ROWS = [
  { __rowId: 1, SKU: 'INV-401', 'Item Name': 'Workstation Pro 16', Warehouse: 'Mumbai-West', 'In Stock': 142, 'Reorder Point': 40, 'Unit Cost': '₹72,000', Status: 'Healthy' },
  { __rowId: 2, SKU: 'INV-402', 'Item Name': 'Mechanical Keyboard', Warehouse: 'Bengaluru-East', 'In Stock': 28, 'Reorder Point': 50, 'Unit Cost': '₹4,200', Status: 'Low Stock' },
  { __rowId: 3, SKU: 'INV-403', 'Item Name': '4K IPS Monitor', Warehouse: 'Frankfurt-Hub', 'In Stock': 86, 'Reorder Point': 30, 'Unit Cost': '₹26,500', Status: 'Healthy' },
  { __rowId: 4, SKU: 'INV-404', 'Item Name': 'Wireless Mouse', Warehouse: 'Mumbai-West', 'In Stock': 310, 'Reorder Point': 80, 'Unit Cost': '₹1,450', Status: 'Healthy' },
  { __rowId: 5, SKU: 'INV-405', 'Item Name': 'ANC Headphones', Warehouse: 'Austin-Central', 'In Stock': 19, 'Reorder Point': 35, 'Unit Cost': '₹11,900', Status: 'Low Stock' },
  { __rowId: 6, SKU: 'INV-406', 'Item Name': 'Thunderbolt Dock', Warehouse: 'Frankfurt-Hub', 'In Stock': 64, 'Reorder Point': 25, 'Unit Cost': '₹9,800', Status: 'Healthy' },
  { __rowId: 7, SKU: 'INV-407', 'Item Name': '1080p Webcam', Warehouse: 'Bengaluru-East', 'In Stock': 95, 'Reorder Point': 30, 'Unit Cost': '₹3,900', Status: 'Healthy' },
  { __rowId: 8, SKU: 'INV-408', 'Item Name': 'USB-C Power Bank', Warehouse: 'Austin-Central', 'In Stock': 14, 'Reorder Point': 40, 'Unit Cost': '₹2,600', Status: 'Critical' },
  { __rowId: 9, SKU: 'INV-409', 'Item Name': 'Tablet Stylus', Warehouse: 'Mumbai-West', 'In Stock': 112, 'Reorder Point': 35, 'Unit Cost': '₹5,400', Status: 'Healthy' },
  { __rowId: 10, SKU: 'INV-410', 'Item Name': 'Mesh Router', Warehouse: 'Frankfurt-Hub', 'In Stock': 47, 'Reorder Point': 20, 'Unit Cost': '₹8,700', Status: 'Healthy' },
  { __rowId: 11, SKU: 'INV-411', 'Item Name': 'Portable SSD 2TB', Warehouse: 'Bengaluru-East', 'In Stock': 53, 'Reorder Point': 25, 'Unit Cost': '₹12,300', Status: 'Healthy' },
];

export const SAMPLE_DATASET_OPTIONS = [
  {
    id: 'sample-sales-2024',
    title: 'Global Sales Performance',
    description: '15 daily transactions across Electronics, Accessories & Audio',
    badge: 'XLSX • 15 rows',
    createDataset: () =>
      buildDatasetModel({
        id: 'sample-sales-2024',
        filename: 'Global_Sales_Performance_Q1.xlsx',
        displayFileName: 'Global_Sales_Performance_Q1.xlsx',
        fileSizeBytes: new Blob([JSON.stringify(SAMPLE_SALES_ROWS)]).size,
        dataSource: 'Sample Dataset',
        columns: DEFAULT_COLUMNS,
        rows: SAMPLE_SALES_ROWS,
      }),
  },
  {
    id: 'sample-customer-churn',
    title: 'Customer Retention & Risk',
    description: '12 B2B accounts with MRR, plan tier, and churn risk level',
    badge: 'CSV • 12 rows',
    createDataset: () =>
      buildDatasetModel({
        id: 'sample-customer-churn',
        filename: 'Customer_Retention_Risk.csv',
        displayFileName: 'Customer_Retention_Risk.csv',
        fileSizeBytes: new Blob([JSON.stringify(SAMPLE_CHURN_ROWS)]).size,
        dataSource: 'Sample Dataset',
        columns: SAMPLE_CHURN_COLUMNS,
        rows: SAMPLE_CHURN_ROWS,
      }),
  },
  {
    id: 'sample-inventory-catalog',
    title: 'Warehouse Inventory Feed',
    description: '11 hardware SKUs across global hubs with stock thresholds',
    badge: 'JSON • 11 rows',
    createDataset: () =>
      buildDatasetModel({
        id: 'sample-inventory-catalog',
        filename: 'Warehouse_Inventory_Feed.json',
        displayFileName: 'Warehouse_Inventory_Feed.json',
        fileSizeBytes: new Blob([JSON.stringify(SAMPLE_INVENTORY_ROWS)]).size,
        dataSource: 'Sample Dataset',
        columns: SAMPLE_INVENTORY_COLUMNS,
        rows: SAMPLE_INVENTORY_ROWS,
      }),
  },
];
