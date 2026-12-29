// Settings-screen "Delete account" flow: entry button -> confirmation panel -> InviteClient.DeleteAccount.
//
// Scene setup (UnityEngine.UI):
//   settings screen
//   ├─ openButton            "アカウントを削除する"
//   └─ confirmPanel (inactive at start)
//        ├─ titleText, bodyText
//        ├─ understandToggle  "内容を理解しました"
//        ├─ deleteButton      "削除する"   (disabled until the toggle is on)
//        ├─ cancelButton      "やめておく"
//        └─ resultText        progress and result messages
// Drag InviteClient (the same object the login screen uses) into `client`.
using System.Collections;
using CureApi;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public class DeleteAccountButton : MonoBehaviour
{
    [SerializeField] InviteClient client;
    [SerializeField] Button openButton;
    [SerializeField] GameObject confirmPanel;
    [SerializeField] Text titleText;
    [SerializeField] Text bodyText;
    [SerializeField] Text resultText;
    [SerializeField] Toggle understandToggle;
    [SerializeField] Button deleteButton;
    [SerializeField] Button cancelButton;
    [SerializeField] string entranceScene = "Entrance";   // the scene with the invite-code screen

    bool busy;

    void Start()
    {
        SetLabel(openButton, AccountTexts.DeleteButton);
        SetLabel(deleteButton, AccountTexts.ConfirmDelete);
        SetLabel(cancelButton, AccountTexts.ConfirmCancel);
        understandToggle.GetComponentInChildren<Text>(true).text = AccountTexts.ConfirmCheck;
        titleText.text = AccountTexts.ConfirmTitle;
        bodyText.text = AccountTexts.ConfirmBody;

        confirmPanel.SetActive(false);
        openButton.onClick.AddListener(Open);
        cancelButton.onClick.AddListener(Close);
        deleteButton.onClick.AddListener(OnDelete);
        understandToggle.onValueChanged.AddListener(_ => RefreshDeleteButton());
    }

    static void SetLabel(Button b, string text) => b.GetComponentInChildren<Text>(true).text = text;

    void Open()
    {
        understandToggle.isOn = false;      // always start from "not confirmed"
        resultText.text = "";
        busy = false;
        confirmPanel.SetActive(true);
        RefreshDeleteButton();
        cancelButton.interactable = true;
    }

    void Close()
    {
        if (busy) return;                   // do not close while the request is in flight
        confirmPanel.SetActive(false);
    }

    void RefreshDeleteButton() => deleteButton.interactable = understandToggle.isOn && !busy;

    void OnDelete()
    {
        if (busy || !understandToggle.isOn) return;   // guards against a double tap
        busy = true;
        deleteButton.interactable = false;
        cancelButton.interactable = false;
        understandToggle.interactable = false;
        resultText.text = AccountTexts.Working;

        client.DeleteAccount(result =>
        {
            busy = false;
            cancelButton.interactable = true;

            switch (result)
            {
                case DeleteResult.Deleted:
                    resultText.text = AccountTexts.Done;
                    cancelButton.interactable = false;
                    StartCoroutine(BackToEntrance());
                    break;

                case DeleteResult.NetworkError:     // nothing was deleted: let the player try again
                    resultText.text = AccountTexts.NetworkError;
                    understandToggle.interactable = true;
                    RefreshDeleteButton();
                    break;

                case DeleteResult.SessionExpired:   // cannot be fixed from the app
                    resultText.text = AccountTexts.Expired;
                    break;

                case DeleteResult.NoSession:
                    resultText.text = AccountTexts.NoSession;
                    break;
            }
        });
    }

    IEnumerator BackToEntrance()
    {
        yield return new WaitForSeconds(1.5f);      // let the player read the message
        SceneManager.LoadScene(entranceScene);
    }
}
