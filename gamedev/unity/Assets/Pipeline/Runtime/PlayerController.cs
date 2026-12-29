using System.Collections;
using UnityEngine;

namespace Pipeline
{
    /// <summary>Phone: left thumb walks (push far to run), right thumb looks, the button uses things. Keyboard: arrows or WASD, Shift, E, mouse.</summary>
    [RequireComponent(typeof(CharacterMotor))]
    public class PlayerController : MonoBehaviour
    {
        public Camera view;
        public float reach = 1.4f, distance = 3.4f;
        CharacterMotor motor;
        Interactable near, held;
        Vector2 stickStart;
        int stick = -1, look = -1;
        float yaw, pitch = 12, talkUntil;
        string said = "";

        void Awake() => motor = GetComponent<CharacterMotor>();

        void Start() { yaw = transform.eulerAngles.y; }

        void Update()
        {
            Vector2 push = new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical")), turn = Vector2.zero;
            bool run = Input.GetKey(KeyCode.LeftShift);
            if (Input.touchCount == 0) stick = look = -1;
            if (Input.touchCount == 0 && Input.GetMouseButton(1)) turn = new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y")) * 4;
            for (int i = 0; i < Input.touchCount; i++)
            {
                var t = Input.GetTouch(i);
                if (t.phase == TouchPhase.Began && !Button().Contains(new Vector2(t.position.x, Screen.height - t.position.y)))
                {
                    if (t.position.x < Screen.width * .5f) { stick = t.fingerId; stickStart = t.position; } else look = t.fingerId;
                }
                if (t.fingerId == stick)
                {
                    var d = (t.position - stickStart) / (Screen.height * .12f);
                    if (d.magnitude > .15f) push = Vector2.ClampMagnitude(d, 1);
                    run |= d.magnitude > 1.5f;
                }
                if (t.fingerId == look) turn = t.deltaPosition / Screen.height * 200;
                if (t.phase == TouchPhase.Ended || t.phase == TouchPhase.Canceled) { if (t.fingerId == stick) stick = -1; if (t.fingerId == look) look = -1; }
            }
            yaw += turn.x;
            pitch = Mathf.Clamp(pitch - turn.y, -10, 55);
            motor.Move(Quaternion.Euler(0, yaw, 0) * new Vector3(push.x, 0, push.y), run);
            near = motor.Busy ? null : held ? held : Interactable.Nearest(transform.position, transform.forward, reach);
            if (Input.GetKeyDown(KeyCode.E)) Use();
        }

        void LateUpdate()
        {
            if (!view) return;
            var eye = transform.position + Vector3.up * 1.45f;
            var way = Quaternion.Euler(pitch, yaw, 0) * Vector3.back;
            float d = distance;
            foreach (var h in Physics.SphereCastAll(eye, .2f, way, distance, ~0, QueryTriggerInteraction.Ignore)) // never look through a wall
                if (!h.transform.IsChildOf(transform) && h.distance > 0) d = Mathf.Min(d, h.distance);
            view.transform.position = eye + way * d;
            view.transform.rotation = Quaternion.LookRotation(-way);
        }

        void Use()
        {
            if (!near) return;
            var item = near.item;
            if (held) { StartCoroutine(PutDown()); return; }
            var it = near;
            var to = it.Closest(transform.position) - transform.position;
            to.y = 0;
            var way = to.sqrMagnitude > .001f ? to.normalized : transform.forward;
            if (item.Can("pick_up")) 
            {
                var mid = it.transform.position - transform.position;
                mid.y = 0;
                mid.Normalize();
                motor.GoTo(it.transform.position - mid * HandReach, mid, ok => { if (ok) StartCoroutine(PickUp(it)); });
            }
            else if (item.Can("sit")) Sit(it);
            else if (item.Can("talk"))
            {
                motor.GoTo(transform.position, way, null);
                var other = it.GetComponent<CharacterMotor>();
                if (other) other.GoTo(other.transform.position, -way, ok => other.Play(item.move));
            }
            else if (item.Can("play_move")) motor.Play(item.move);
            if (!string.IsNullOrEmpty(item.text)) { said = item.name + ": " + item.text; talkUntil = Time.time + 5; }
        }

        const float HandThere = 1.6f, HandReach = .7f, SitBack = .33f; // measured from the recorded moves

        static void Solid(Interactable i, bool on) { foreach (var c in i.GetComponentsInChildren<Collider>(true)) c.enabled = on; }

        /// <summary>Walks round to the front of the seat, turns its back to it and sits. The recorded move ends standing again.</summary>
        void Sit(Interactable seat)
        {
            var front = transform.position - seat.transform.position;
            front.y = 0;
            front = front.sqrMagnitude > .01f ? front.normalized : Vector3.forward;
            Solid(seat, false); // the body has to overlap the seat's box to sit on it
            motor.GoTo(seat.transform.position + front * SitBack, front, ok => { if (ok) motor.Play("sit down"); StartCoroutine(StandUp(seat)); });
        }

        IEnumerator StandUp(Interactable seat)
        {
            while (motor.Busy) yield return null;
            while (Vector3.Distance(transform.position, seat.transform.position) < .6f) yield return null;
            Solid(seat, true);
        }

        /// <summary>The thing moves with the hand from the moment the hand has reached it.</summary>
        IEnumerator PickUp(Interactable i)
        {
            var hand = motor.Hand;
            if (!hand || !motor.Play("pick up")) yield break;
            yield return new WaitForSeconds(HandThere);
            Solid(i, false);
            i.transform.SetParent(hand, true);
            held = i;
        }

        /// <summary>The same move, letting go when the hand is low.</summary>
        IEnumerator PutDown()
        {
            if (!motor.Play("pick up")) yield break;
            yield return new WaitForSeconds(HandThere);
            held.transform.SetParent(null, true);
            var it = held;
            held = null;
            Vector3 from = it.transform.position, to = from;
            to.y = transform.position.y;
            var turn = it.transform.rotation;
            for (float t = 0; t < 1; t += Time.deltaTime * 4) // the last bit, down to the floor
            {
                it.transform.SetPositionAndRotation(Vector3.Lerp(from, to, t * t), Quaternion.Slerp(turn, Quaternion.Euler(0, turn.eulerAngles.y, 0), t));
                yield return null;
            }
            it.transform.SetPositionAndRotation(to, Quaternion.Euler(0, turn.eulerAngles.y, 0));
            Solid(it, true);
        }

        static Rect Button()
        {
            float s = Screen.height * .13f;
            return new Rect(Screen.width - s * 2.6f, Screen.height - s * 1.5f, s * 2.2f, s);
        }

        void OnGUI()
        {
            GUI.skin.button.fontSize = GUI.skin.label.fontSize = Mathf.Max(14, Screen.height / 28);
            if (near && GUI.Button(Button(), held ? "Put down" : near.item.name)) Use();
            if (Time.time < talkUntil) GUI.Label(new Rect(Screen.width * .1f, Screen.height * .06f, Screen.width * .8f, Screen.height * .2f), said);
        }
    }
}
