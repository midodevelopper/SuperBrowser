//! NativeShim Main Entry Point
//!
//! Windows service that provides network-level fingerprinting for Super Browser.
//! Can run as a Windows service or standalone for development.

use std::ffi::OsString;
use std::sync::Arc;
use std::time::Duration;

use anyhow::Result;
use tokio::signal;
use tracing::{info, error};
use tracing_subscriber::{fmt, EnvFilter, prelude::*};

use network_shim::{config::Config, control_api, create_shared_state};

#[cfg(windows)]
use windows_service::{
    define_windows_service,
    service::{
        ServiceControl, ServiceControlAccept, ServiceExitCode, ServiceState, ServiceStatus,
        ServiceType,
    },
    service_control_handler::{self, ServiceControlHandlerResult},
    service_dispatcher,
};

const SERVICE_NAME: &str = "SuperBrowserNativeShim";
const SERVICE_TYPE: ServiceType = ServiceType::OWN_PROCESS;

#[cfg(windows)]
define_windows_service!(ffi_service_main, service_main);

#[cfg(windows)]
fn service_main(arguments: Vec<OsString>) {
    if let Err(e) = run_service(arguments) {
        error!("Service error: {}", e);
    }
}

#[cfg(windows)]
fn run_service(_arguments: Vec<OsString>) -> Result<()> {
    // Create a channel for shutdown signaling
    let (shutdown_tx, shutdown_rx) = tokio::sync::oneshot::channel();
    let shutdown_tx = Arc::new(std::sync::Mutex::new(Some(shutdown_tx)));

    // Register service control handler
    let shutdown_tx_clone = shutdown_tx.clone();
    let status_handle = service_control_handler::register(
        SERVICE_NAME,
        move |control_event| -> ServiceControlHandlerResult {
            match control_event {
                ServiceControl::Stop | ServiceControl::Shutdown => {
                    // Send shutdown signal
                    if let Ok(mut guard) = shutdown_tx_clone.lock() {
                        if let Some(tx) = guard.take() {
                            let _ = tx.send(());
                        }
                    }
                    ServiceControlHandlerResult::NoError
                }
                ServiceControl::Interrogate => ServiceControlHandlerResult::NoError,
                _ => ServiceControlHandlerResult::NotImplemented,
            }
        },
    )?;

    // Set service as running
    status_handle.set_service_status(ServiceStatus {
        service_type: SERVICE_TYPE,
        current_state: ServiceState::Running,
        controls_accepted: ServiceControlAccept::STOP | ServiceControlAccept::SHUTDOWN,
        exit_code: ServiceExitCode::Win32(0),
        checkpoint: 0,
        wait_hint: Duration::default(),
        process_id: None,
    })?;

    // Run the main async runtime
    let runtime = tokio::runtime::Runtime::new()?;
    runtime.block_on(async {
        run_server_with_shutdown(shutdown_rx).await
    })?;

    // Set service as stopped
    status_handle.set_service_status(ServiceStatus {
        service_type: SERVICE_TYPE,
        current_state: ServiceState::Stopped,
        controls_accepted: ServiceControlAccept::empty(),
        exit_code: ServiceExitCode::Win32(0),
        checkpoint: 0,
        wait_hint: Duration::default(),
        process_id: None,
    })?;

    Ok(())
}

async fn run_server_with_shutdown(
    shutdown_rx: tokio::sync::oneshot::Receiver<()>,
) -> Result<()> {
    let config = Config::from_env();

    info!(
        "NativeShim starting on port {}",
        config.control_port
    );

    let state = create_shared_state(config.control_port);
    let app = control_api::create_router(state);

    let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{}", config.control_port))
        .await?;

    info!("Control API listening on http://127.0.0.1:{}", config.control_port);

    axum::serve(listener, app)
        .with_graceful_shutdown(async move {
            let _ = shutdown_rx.await;
            info!("Shutdown signal received");
        })
        .await?;

    info!("NativeShim stopped");
    Ok(())
}

fn setup_logging() {
    let filter = EnvFilter::try_from_default_env()
        .unwrap_or_else(|_| EnvFilter::new("info,network_shim=debug"));

    tracing_subscriber::registry()
        .with(filter)
        .with(fmt::layer().with_target(true))
        .init();
}

#[tokio::main]
async fn main() -> Result<()> {
    // Check if running as service or standalone
    let args: Vec<String> = std::env::args().collect();

    if args.len() > 1 && args[1] == "--service" {
        // Run as Windows service
        #[cfg(windows)]
        {
            service_dispatcher::start(SERVICE_NAME, ffi_service_main)?;
        }
        #[cfg(not(windows))]
        {
            eprintln!("Windows service mode is only available on Windows");
            std::process::exit(1);
        }
    } else {
        // Run standalone (development mode)
        setup_logging();

        info!("Starting NativeShim in standalone mode");
        info!("Press Ctrl+C to stop");

        let config = Config::from_env();
        let state = create_shared_state(config.control_port);
        let app = control_api::create_router(state);

        let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{}", config.control_port))
            .await?;

        info!("Control API listening on http://127.0.0.1:{}", config.control_port);

        axum::serve(listener, app)
            .with_graceful_shutdown(shutdown_signal())
            .await?;

        info!("NativeShim stopped");
    }

    Ok(())
}

async fn shutdown_signal() {
    let ctrl_c = async {
        signal::ctrl_c()
            .await
            .expect("Failed to install Ctrl+C handler");
    };

    #[cfg(unix)]
    let terminate = async {
        signal::unix::signal(signal::unix::SignalKind::terminate())
            .expect("Failed to install signal handler")
            .recv()
            .await;
    };

    #[cfg(not(unix))]
    let terminate = std::future::pending::<()>();

    tokio::select! {
        _ = ctrl_c => {},
        _ = terminate => {},
    }

    info!("Shutdown signal received");
}
