export function formatCurrency(amount: number, locale: string = 'en-US', currency: string = 'USD'): string {
  try {
    const noDecimals = currency === 'JPY' || currency === 'CNY' || currency === 'SAR' || currency === 'AED' || currency === 'KRW';
    return new Intl.NumberFormat(locale, {
      style: 'currency',
      currency: currency,
      minimumFractionDigits: noDecimals ? 0 : 2,
      maximumFractionDigits: noDecimals ? 0 : 2,
    }).format(amount);
  } catch (e) {
    return `${currency} ${amount.toFixed(2)}`;
  }
}

export function formatNumber(value: number, locale: string = 'en-US'): string {
  try {
    return new Intl.NumberFormat(locale).format(value);
  } catch (e) {
    return value.toString();
  }
}

export function formatDate(dateInput: string | Date | null | undefined, locale: string = 'en-US', formatPattern?: string): string {
  if (!dateInput) return '';
  const date = typeof dateInput === 'string' ? new Date(dateInput) : dateInput;
  if (isNaN(date.getTime())) return '';

  try {
    // If explicit pattern is provided, we can map to standard options
    let options: Intl.DateTimeFormatOptions = { year: 'numeric', month: '2-digit', day: '2-digit' };
    
    if (formatPattern) {
      if (formatPattern.includes('DD.MM.YYYY') || formatPattern.includes('DD/MM/YYYY')) {
        options = { day: '2-digit', month: '2-digit', year: 'numeric' };
      } else if (formatPattern.includes('YYYY/MM/DD') || formatPattern.includes('YYYY-MM-DD')) {
        options = { year: 'numeric', month: '2-digit', day: '2-digit' };
      } else {
        options = { month: '2-digit', day: '2-digit', year: 'numeric' };
      }
    }
    
    return new Intl.DateTimeFormat(locale, options).format(date);
  } catch (e) {
    return date.toLocaleDateString();
  }
}

export function formatTime(dateInput: string | Date | null | undefined, locale: string = 'en-US', timeFormat: string = '12h'): string {
  if (!dateInput) return '';
  const date = typeof dateInput === 'string' ? new Date(dateInput) : dateInput;
  if (isNaN(date.getTime())) return '';

  try {
    const hour12 = timeFormat === '12h';
    return new Intl.DateTimeFormat(locale, {
      hour: '2-digit',
      minute: '2-digit',
      hour12: hour12,
    }).format(date);
  } catch (e) {
    return date.toLocaleTimeString();
  }
}

export function isRTL(locale: string): boolean {
  return locale === 'ar-SA' || locale.startsWith('ar');
}

export function formatDateTime(dateInput: string | Date | null | undefined, locale: string = 'en-US', formatPattern?: string, timeFormat: string = '12h'): string {
  if (!dateInput) return '';
  const date = typeof dateInput === 'string' ? new Date(dateInput) : dateInput;
  if (isNaN(date.getTime())) return '';
  
  const dateStr = formatDate(date, locale, formatPattern);
  const timeStr = formatTime(date, locale, timeFormat);
  return `${dateStr} ${timeStr}`;
}
