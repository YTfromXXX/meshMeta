// Cure-API invite client for Unity (2021.3+). No third-party packages.
// Attach to any GameObject, or call InviteClient.Redeem(...) from your own UI code.
//
// Flow: player types the invite code -> consent screen -> Redeem() -> token saved -> /me check.
// Privacy: sends only the code, a random per-install id, and the consent flags.
// It never reads cookies, advertising IDs or device identifiers.
using System;
using System.Collections;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace CureApi
{
    [Serializable] public class ConsentDto { public bool terms; public bool analytics; public int version; }

    [Serializable] public class RedeemRequest
    {
        public string code;
        public string install_id;
        public bool age_confirmed;
        public ConsentDto consent;
    }

    [Serializable] public class RedeemResponse { public string token; public string user_id; public string scope; }
    [Serializable] public class ErrorResponse { public string error; }
    [Serializable] public class MeResponse { public string user_id; public string scope; public string token; }

    public enum DeleteResult { Deleted, NoSession, SessionExpired, NetworkError }

    public class InviteClient : MonoBehaviour
    {
        // Production must be https. Plain http is allowed only inside the Editor for local testing.
        [SerializeField] string baseUrl = "https://invite.example.com";

        const string TokenKey = "cure.token";
        const string InstallKey = "cure.install_id";

        // Random id generated once per install. Not a hardware or advertising identifier.
        static string InstallId()
        {
            var id = PlayerPrefs.GetString(InstallKey, "");
            if (string.IsNullOrEmpty(id))
            {
                id = Guid.NewGuid().ToString("N");
                PlayerPrefs.SetString(InstallKey, id);
            }
            return id;
        }

        // NOTE: PlayerPrefs is plain storage. For a shipped game keep the token in the
        // platform keystore (Android Keystore / iOS Keychain) through a plugin of your choice.
        public static string SavedToken => PlayerPrefs.GetString(TokenKey, "");

        bool UrlAllowed() => baseUrl.StartsWith("https://") || (Application.isEditor && baseUrl.StartsWith("http://"));

        public void Redeem(string code, bool ageConfirmed, bool analyticsConsent,
                           Action<RedeemResponse> onOk, Action<string> onError)
        {
            StartCoroutine(RedeemRoutine(code, ageConfirmed, analyticsConsent, onOk, onError));
        }

        IEnumerator RedeemRoutine(string code, bool ageConfirmed, bool analyticsConsent,
                                  Action<RedeemResponse> onOk, Action<string> onError)
        {
            if (!UrlAllowed()) { onError?.Invoke("insecure_url"); yield break; }

            var payload = new RedeemRequest
            {
                code = (code ?? "").Trim().ToUpperInvariant(),
                install_id = InstallId(),
                age_confirmed = ageConfirmed,
                // terms=true only because this method is called AFTER the player accepted the consent screen.
                consent = new ConsentDto { terms = true, analytics = analyticsConsent, version = ConsentTexts.Version },
            };

            using (var req = new UnityWebRequest(baseUrl + "/redeem", "POST"))
            {
                req.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(JsonUtility.ToJson(payload)));
                req.downloadHandler = new DownloadHandlerBuffer();
                req.SetRequestHeader("Content-Type", "application/json");
                req.timeout = 10;
                yield return req.SendWebRequest();

                if (req.result == UnityWebRequest.Result.Success)
                {
                    var ok = JsonUtility.FromJson<RedeemResponse>(req.downloadHandler.text);
                    PlayerPrefs.SetString(TokenKey, ok.token);
                    PlayerPrefs.Save();
                    onOk?.Invoke(ok);
                }
                else
                {
                    // The server answers 400 with {"error": "invalid_or_expired" | "consent_required" | "consent_outdated"},
                    // 429 when too many attempts. Show one friendly message; do not hint which part was wrong.
                    string reason = "network_error";
                    if (req.result == UnityWebRequest.Result.ProtocolError)
                    {
                        try { reason = JsonUtility.FromJson<ErrorResponse>(req.downloadHandler.text).error; }
                        catch { reason = "server_error"; }
                    }
                    onError?.Invoke(reason);
                }
            }
        }

        // Erases the account on the server, then forgets the token and the install id on this device.
        // Deleted        -> server data is gone; send the player back to the entrance.
        // NoSession      -> nothing saved on this device; there is no account to delete from here.
        // SessionExpired -> the server no longer accepts the saved token (idle for more than 30 days);
        //                   the account can only be deleted through the contact window in the privacy policy.
        // NetworkError   -> nothing changed; the token is kept so the player can simply try again.
        public void DeleteAccount(Action<DeleteResult> done)
        {
            StartCoroutine(DeleteRoutine(done));
        }

        IEnumerator DeleteRoutine(Action<DeleteResult> done)
        {
            var token = SavedToken;
            if (string.IsNullOrEmpty(token)) { done?.Invoke(DeleteResult.NoSession); yield break; }
            if (!UrlAllowed()) { done?.Invoke(DeleteResult.NetworkError); yield break; }

            using (var req = UnityWebRequest.Delete(baseUrl + "/me"))
            {
                req.downloadHandler = new DownloadHandlerBuffer();
                req.SetRequestHeader("Authorization", "Bearer " + token);
                req.timeout = 10;
                yield return req.SendWebRequest();

                if (req.result == UnityWebRequest.Result.Success)
                {
                    PlayerPrefs.DeleteKey(TokenKey);
                    PlayerPrefs.DeleteKey(InstallKey);
                    PlayerPrefs.Save();
                    done?.Invoke(DeleteResult.Deleted);
                }
                else if (req.responseCode == 401)
                {
                    PlayerPrefs.DeleteKey(TokenKey);
                    PlayerPrefs.Save();
                    done?.Invoke(DeleteResult.SessionExpired);
                }
                else
                {
                    done?.Invoke(DeleteResult.NetworkError);
                }
            }
        }

        // Call on app start: true when the saved token is still valid.
        public void CheckSession(Action<bool, MeResponse> done)
        {
            StartCoroutine(MeRoutine(done));
        }

        IEnumerator MeRoutine(Action<bool, MeResponse> done)
        {
            var token = SavedToken;
            if (string.IsNullOrEmpty(token) || !UrlAllowed()) { done?.Invoke(false, null); yield break; }

            using (var req = UnityWebRequest.Get(baseUrl + "/me"))
            {
                req.SetRequestHeader("Authorization", "Bearer " + token);
                req.timeout = 10;
                yield return req.SendWebRequest();
                if (req.result == UnityWebRequest.Result.Success)
                {
                    var me = JsonUtility.FromJson<MeResponse>(req.downloadHandler.text);
                    if (!string.IsNullOrEmpty(me.token))          // sliding session: keep the fresh token
                    {
                        PlayerPrefs.SetString(TokenKey, me.token);
                        PlayerPrefs.Save();
                    }
                    done?.Invoke(true, me);
                }
                else
                {
                    if (req.responseCode == 401) PlayerPrefs.DeleteKey(TokenKey); // expired or tampered
                    done?.Invoke(false, null);
                }
            }
        }
    }
}
