// Minimal UI glue. Wire the fields in the Inspector (UnityEngine.UI or TMP both work with small edits).
using CureApi;
using UnityEngine;
using UnityEngine.UI;

public class InviteLoginExample : MonoBehaviour
{
    [SerializeField] InviteClient client;
    [SerializeField] InputField codeInput;       // "CURE-XXXX-XXXX-XXXX"
    [SerializeField] Toggle termsToggle;         // required, off by default
    [SerializeField] Toggle analyticsToggle;     // optional, off by default
    [SerializeField] Toggle ageToggle;           // shown only for adult-rated sub-stories
    [SerializeField] Button enterButton;
    [SerializeField] Text message;

    void Start()
    {
        // Fill the labels from ConsentTexts so the wording lives in one place.
        termsToggle.GetComponentInChildren<Text>(true).text = ConsentTexts.TermsLabel;
        analyticsToggle.GetComponentInChildren<Text>(true).text = ConsentTexts.AnalyticsLabel;
        ageToggle.GetComponentInChildren<Text>(true).text = ConsentTexts.AgeLabel;
        enterButton.interactable = false;
        termsToggle.onValueChanged.AddListener(v => enterButton.interactable = v);
        enterButton.onClick.AddListener(OnEnter);

        // Skip the screen when a valid session already exists.
        client.CheckSession((valid, me) =>
        {
            if (valid) Enter(me.scope);
        });
    }

    void OnEnter()
    {
        enterButton.interactable = false;
        message.text = "確認中...";
        client.Redeem(codeInput.text, ageToggle.isOn, analyticsToggle.isOn,
            ok => Enter(ok.scope),
            err =>
            {
                enterButton.interactable = termsToggle.isOn;
                message.text = err switch
                {
                    "consent_required" => ConsentTexts.ErrConsent,
                    "consent_outdated" => ConsentTexts.ErrOutdated,
                    "too_many_requests" => ConsentTexts.ErrTooMany,
                    "network_error" => ConsentTexts.ErrNetwork,
                    _ => ConsentTexts.ErrInvalid,   // one message for every other failure
                };
            });
    }

    void Enter(string scope)
    {
        message.text = "ようこそ。";
        // Load the sub-story scene for this scope (e.g. "substory"). Save layers sync per account on your server.
        // UnityEngine.SceneManagement.SceneManager.LoadScene(scope);
    }
}
