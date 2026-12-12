#[cfg(target_os = "windows")]
mod imp {
    use std::sync::Once;
    use windows::core::HSTRING;
    use windows::Data::Xml::Dom::XmlDocument;
    use windows::UI::Notifications::{ToastNotification, ToastNotificationManager};
    use windows::Win32::Foundation::RPC_E_CHANGED_MODE;
    use windows::Win32::System::Registry::{
        RegCloseKey, RegCreateKeyW, RegSetValueExW, HKEY, HKEY_CURRENT_USER, REG_SZ,
    };
    use windows::Win32::System::WinRT::{RoInitialize, RO_INIT_MULTITHREADED};

    const APP_USER_MODEL_ID: &str = "com.genie3d.app";
    const APP_DISPLAY_NAME: &str = "Genie3D Preview Alpha";

    static REGISTER_AUMID: Once = Once::new();

    fn ensure_aumid_registered() {
        REGISTER_AUMID.call_once(|| {
            let subkey = HSTRING::from(format!(
                "Software\\Classes\\AppUserModelId\\{}",
                APP_USER_MODEL_ID
            ));
            let value_name = HSTRING::from("DisplayName");
            let value_data: Vec<u16> = APP_DISPLAY_NAME
                .encode_utf16()
                .chain(std::iter::once(0))
                .collect();

            unsafe {
                let mut hkey = HKEY::default();
                let status = RegCreateKeyW(HKEY_CURRENT_USER, &subkey, &mut hkey);
                if status.is_ok() {
                    let bytes = std::slice::from_raw_parts(
                        value_data.as_ptr() as *const u8,
                        value_data.len() * std::mem::size_of::<u16>(),
                    );
                    let _ = RegSetValueExW(hkey, &value_name, Some(0), REG_SZ, Some(bytes));
                    let _ = RegCloseKey(hkey);
                }
            }
        });
    }

    fn escape_xml(input: &str) -> String {
        let mut out = String::with_capacity(input.len());
        for ch in input.chars() {
            match ch {
                '&' => out.push_str("&amp;"),
                '<' => out.push_str("&lt;"),
                '>' => out.push_str("&gt;"),
                '"' => out.push_str("&quot;"),
                '\'' => out.push_str("&apos;"),
                _ => out.push(ch),
            }
        }
        out
    }

    pub fn send(title: String, body: String, tag: Option<String>) -> Result<(), String> {
        ensure_aumid_registered();

        unsafe {
            if let Err(err) = RoInitialize(RO_INIT_MULTITHREADED) {
                if err.code() != RPC_E_CHANGED_MODE {
                    return Err(format!("WinRT initialization failed: {err}"));
                }
            }
        }

        let safe_title = escape_xml(title.trim());
        let safe_body = escape_xml(body.trim());
        let xml = if safe_body.is_empty() {
            format!(
                "<toast><visual><binding template=\"ToastGeneric\"><text>{}</text></binding></visual></toast>",
                safe_title
            )
        } else {
            format!(
                "<toast><visual><binding template=\"ToastGeneric\"><text>{}</text><text>{}</text></binding></visual></toast>",
                safe_title, safe_body
            )
        };

        let doc = XmlDocument::new().map_err(|e| format!("Failed to create toast XML: {e}"))?;
        doc.LoadXml(&HSTRING::from(xml))
            .map_err(|e| format!("Failed to parse toast XML: {e}"))?;

        let toast = ToastNotification::CreateToastNotification(&doc)
            .map_err(|e| format!("Failed to create ToastNotification: {e}"))?;

        if let Some(raw_tag) = tag {
            let trimmed: String = raw_tag.trim().chars().take(64).collect();
            if !trimmed.is_empty() {
                let _ = toast.SetTag(&HSTRING::from(trimmed));
            }
        }

        let notifier =
            ToastNotificationManager::CreateToastNotifierWithId(&HSTRING::from(APP_USER_MODEL_ID))
                .map_err(|e| format!("Failed to create ToastNotifier: {e}"))?;

        notifier
            .Show(&toast)
            .map_err(|e| format!("Failed to show ToastNotification: {e}"))?;

        Ok(())
    }
}

#[cfg(not(target_os = "windows"))]
mod imp {
    pub fn send(_title: String, _body: String, _tag: Option<String>) -> Result<(), String> {
        Ok(())
    }
}

#[tauri::command]
pub async fn send_desktop_notification(
    title: String,
    body: String,
    tag: Option<String>,
) -> Result<(), String> {
    if title.trim().is_empty() {
        return Ok(());
    }
    tokio::task::spawn_blocking(move || imp::send(title, body, tag))
        .await
        .map_err(|e| format!("Notification task failed: {e}"))?
}
