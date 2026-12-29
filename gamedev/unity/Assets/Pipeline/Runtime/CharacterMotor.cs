using System;
using System.Collections;
using UnityEngine;

namespace Pipeline
{
    /// <summary>Moves a person and keeps the legs in step with the ground covered. Anything can drive it: a player, a script, an AI.</summary>
    [RequireComponent(typeof(CharacterController))]
    public class CharacterMotor : MonoBehaviour
    {
        public float walkSpeed = 1.4f, runSpeed = 3.5f, turnSpeed = 540f;
        static readonly int Speed = Animator.StringToHash("speed");
        CharacterController body;
        Animator animator;
        Vector3 velocity;
        float fall, busyUntil;

        bool going;

        public bool Busy => going || Time.time < busyUntil;

        void Awake()
        {
            body = GetComponent<CharacterController>();
            animator = GetComponentInChildren<Animator>();
        }

        /// <summary>wish: direction on the ground, length 0 to 1. Call once a frame.</summary>
        public void Move(Vector3 wish, bool run)
        {
            if (going) return; // on the way to a place by itself
            Step(Busy ? Vector3.zero : wish, run, true);
        }

        void Step(Vector3 wish, bool run, bool turn)
        {
            wish.y = 0;
            wish = Busy && !going ? Vector3.zero : Vector3.ClampMagnitude(wish, 1);
            velocity = Vector3.MoveTowards(velocity, wish * (run ? runSpeed : walkSpeed), 9 * Time.deltaTime);
            if (turn && velocity.sqrMagnitude > .01f)
                transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(velocity), turnSpeed * Time.deltaTime);
            fall = body.isGrounded ? -1 : fall + Physics.gravity.y * Time.deltaTime;
            body.Move((velocity + Vector3.up * fall) * Time.deltaTime);
            if (animator) animator.SetFloat(Speed, new Vector3(body.velocity.x, 0, body.velocity.z).magnitude);
        }

        /// <summary>Walks to a spot, turns to face a way, then does something. Gives up after five seconds if something is in the way.</summary>
        public void GoTo(Vector3 spot, Vector3 face, Action<bool> then) { if (!Busy) StartCoroutine(Going(spot, face, then)); }

        IEnumerator Going(Vector3 spot, Vector3 face, Action<bool> then)
        {
            going = true;
            float end = Time.time + 5;
            Vector3 Left() { var d = spot - transform.position; d.y = 0; return d; }
            while (Left().magnitude > .06f && Time.time < end) { Step(Vector3.ClampMagnitude(Left() * 3, 1), false, Left().magnitude > .25f); yield return null; }
            bool there = Left().magnitude < .15f;
            face.y = 0;
            var look = face.sqrMagnitude > 0 ? Quaternion.LookRotation(face) : transform.rotation;
            while (there && Quaternion.Angle(transform.rotation, look) > 1) { Step(Vector3.zero, false, false); transform.rotation = Quaternion.RotateTowards(transform.rotation, look, turnSpeed * .5f * Time.deltaTime); yield return null; }
            going = false;
            then?.Invoke(there);
        }

        /// <summary>Acts out a recorded move from start to end. False when this person does not know it.</summary>
        public bool Play(string move)
        {
            if (!animator || Busy) return false;
            int state = Animator.StringToHash("Base Layer." + move);
            if (!animator.HasState(0, state)) return false;
            foreach (var c in animator.runtimeAnimatorController.animationClips)
                if (c.name == move) busyUntil = Time.time + c.length;
            animator.CrossFadeInFixedTime(state, .25f);
            return true;
        }

        public Transform Hand => animator ? Find(animator.transform, "RightHand") : null;

        static Transform Find(Transform t, string name)
        {
            if (t.name == name) return t;
            foreach (Transform c in t) { var r = Find(c, name); if (r) return r; }
            return null;
        }
    }
}
