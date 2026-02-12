import * as React from 'react';

const TOAST_LIMIT = 5;
const TOAST_REMOVE_DELAY = 5000;

type ToastVariant = 'default' | 'destructive';

export interface Toast {
  id: string;
  title?: string;
  description?: string;
  variant?: ToastVariant;
}

interface ToastState {
  toasts: Toast[];
}

type ToastAction =
  | { type: 'ADD_TOAST'; toast: Toast }
  | { type: 'REMOVE_TOAST'; id: string }
  | { type: 'DISMISS_TOAST'; id?: string };

let count = 0;

function genId() {
  count = (count + 1) % Number.MAX_VALUE;
  return count.toString();
}

const toastTimeouts = new Map<string, ReturnType<typeof setTimeout>>();

function reducer(state: ToastState, action: ToastAction): ToastState {
  switch (action.type) {
    case 'ADD_TOAST':
      return {
        ...state,
        toasts: [action.toast, ...state.toasts].slice(0, TOAST_LIMIT),
      };
    case 'REMOVE_TOAST':
      return {
        ...state,
        toasts: state.toasts.filter((t) => t.id !== action.id),
      };
    case 'DISMISS_TOAST': {
      const { id } = action;
      if (id) {
        return {
          ...state,
          toasts: state.toasts.filter((t) => t.id !== id),
        };
      }
      return { ...state, toasts: [] };
    }
    default:
      return state;
  }
}

const listeners: Array<(state: ToastState) => void> = [];
let memoryState: ToastState = { toasts: [] };

function dispatch(action: ToastAction) {
  memoryState = reducer(memoryState, action);
  listeners.forEach((listener) => listener(memoryState));
}

interface ToastOptions {
  title?: string;
  description?: string;
  variant?: ToastVariant;
}

function toast({ title, description, variant = 'default' }: ToastOptions) {
  const id = genId();

  dispatch({
    type: 'ADD_TOAST',
    toast: { id, title, description, variant },
  });

  // Auto-dismiss after delay
  const timeout = setTimeout(() => {
    dispatch({ type: 'REMOVE_TOAST', id });
    toastTimeouts.delete(id);
  }, TOAST_REMOVE_DELAY);

  toastTimeouts.set(id, timeout);

  return {
    id,
    dismiss: () => {
      const existingTimeout = toastTimeouts.get(id);
      if (existingTimeout) {
        clearTimeout(existingTimeout);
        toastTimeouts.delete(id);
      }
      dispatch({ type: 'REMOVE_TOAST', id });
    },
  };
}

function useToast() {
  const [state, setState] = React.useState<ToastState>(memoryState);

  React.useEffect(() => {
    listeners.push(setState);
    return () => {
      const index = listeners.indexOf(setState);
      if (index > -1) {
        listeners.splice(index, 1);
      }
    };
  }, []);

  return {
    ...state,
    toast,
    dismiss: (id?: string) => dispatch({ type: 'DISMISS_TOAST', id }),
  };
}

export { useToast, toast };
