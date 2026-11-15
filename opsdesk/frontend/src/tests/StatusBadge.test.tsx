import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { StatusBadge, SlaBadge } from '../foundation/StatusBadge';

describe('StatusBadge', () => {
  it('renders correct label and styles for New status', () => {
    render(<StatusBadge status="new" />);
    expect(screen.getByText('New')).toBeInTheDocument();
  });

  it('renders correct label for Escalated status', () => {
    render(<StatusBadge status="escalated" />);
    expect(screen.getByText('Escalated')).toBeInTheDocument();
  });

  it('renders SlaBadge with correct states', () => {
    const { rerender } = render(<SlaBadge slaState="at_risk" />);
    expect(screen.getByText('At Risk')).toBeInTheDocument();

    rerender(<SlaBadge slaState="breached" />);
    expect(screen.getByText('Breached')).toBeInTheDocument();

    rerender(<SlaBadge slaState="on_track" />);
    expect(screen.getByText('On Track')).toBeInTheDocument();
  });
});
