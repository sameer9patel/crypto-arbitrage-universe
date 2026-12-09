import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';

type Currency = 'USD' | 'INR';

interface CurrencyContextValue {
  currency: Currency;
  rate: number | null;
  rateDate: string | null;
  rateError: boolean;
  setCurrency: (currency: Currency) => void;
  formatMoney: (usdAmount: number) => string;
  toUsd: (displayAmount: number) => number;
  fromUsd: (usdAmount: number) => number;
}

const CurrencyContext = createContext<CurrencyContextValue | null>(null);

export const CurrencyProvider: React.FC<React.PropsWithChildren> = ({ children }) => {
  const [currency, setCurrencyState] = useState<Currency>('USD');
  const [rate, setRate] = useState<number | null>(null);
  const [rateDate, setRateDate] = useState<string | null>(null);
  const [rateError, setRateError] = useState(false);

  useEffect(() => {
    let active = true;

    const fetchRate = async () => {
      try {
        const response = await fetch('https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR');
        if (!response.ok) {
          throw new Error(`Exchange-rate service returned ${response.status}`);
        }

        const data: { date: string; rates: { INR: number } } = await response.json();
        if (!Number.isFinite(data.rates?.INR) || data.rates.INR <= 0) {
          throw new Error('Exchange-rate service returned an invalid USD/INR rate');
        }

        if (active) {
          setRate(data.rates.INR);
          setRateDate(data.date);
          setRateError(false);
          if (window.localStorage.getItem('crypto-arbitrage-currency') === 'INR') {
            setCurrencyState('INR');
          }
        }
      } catch (error) {
        if (active) {
          console.error('Failed to load USD/INR reference rate:', error);
          setRateError(true);
        }
      }
    };

    fetchRate();
    const interval = window.setInterval(fetchRate, 6 * 60 * 60 * 1000);
    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, []);

  const value = useMemo<CurrencyContextValue>(() => {
    const multiplier = currency === 'INR' && rate ? rate : 1;
    return {
      currency,
      rate,
      rateDate,
      rateError,
      setCurrency: (nextCurrency) => {
        if (nextCurrency === 'INR' && rate === null) return;
        setCurrencyState(nextCurrency);
        window.localStorage.setItem('crypto-arbitrage-currency', nextCurrency);
      },
      formatMoney: (usdAmount) =>
        new Intl.NumberFormat(currency === 'INR' ? 'en-IN' : 'en-US', {
          style: 'currency',
          currency,
          minimumFractionDigits: 2,
          maximumFractionDigits: 2,
        }).format(usdAmount * multiplier),
      toUsd: (displayAmount) => displayAmount / multiplier,
      fromUsd: (usdAmount) => usdAmount * multiplier,
    };
  }, [currency, rate, rateDate, rateError]);

  return <CurrencyContext.Provider value={value}>{children}</CurrencyContext.Provider>;
};

export const useCurrency = (): CurrencyContextValue => {
  const context = useContext(CurrencyContext);
  if (!context) {
    throw new Error('useCurrency must be used within a CurrencyProvider');
  }
  return context;
};
