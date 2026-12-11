# 1. The problem and the idea (RAG)

## The problem

A pharmaceutical distributor in Argentina must comply with dozens of regulations: laws, decrees and
ANMAT (the national drug agency) dispositions. These regulations **amend each other**. For example,
the regime for importing an unregistered drug for a specific patient was issued in 2016 and changed
in 2017 and again in 2019.

When someone in the regulatory team asks *"what do I need to import this drug for a patient?"*, they
need three things:

1. **which** regulation applies,
2. **which article** says it,
3. whether that article is **still in force**.

Getting it wrong is expensive: a rejected import, an ANMAT investigation, or a patient left without
treatment.

## Why a plain LLM is not enough

An LLM on its own **answers from memory**. It does not know Argentine health regulations in detail,
and when it does not know, it makes things up with confidence. This is called *hallucination*.

## The idea: RAG, an open-book exam

**RAG** (*Retrieval-Augmented Generation*) turns a closed-book exam into an open-book one:

1. **Retrieve:** search the regulations for the articles related to the question.
2. **Augment:** give the LLM the question **plus those articles**.
3. **Generate:** the LLM answers **based only on those articles**, and cites them.

This is exactly what chapter 8 of *Hands-On Large Language Models* teaches (p. 349–354: "grounded
generation").

## What this project adds: time

The book's pipeline has no notion of **time**. A standard RAG finds the 2016 article, cites it with
full confidence, and has no idea it was amended in 2019.

This project adds **validity** as a first-class piece of data:

- every regulation carries `amended_by` / `repealed_by` metadata, verified by hand;
- the **code** (not the LLM) decides whether to show a warning such as *"Disp. 10401/2016 was repealed by Disp. 10874/2017, itself repealed by Disp. 4616/2019 (in force)"*;
- if no verifiable answer exists, the system **abstains** instead of guessing.

> A standard RAG confidently cites an article that is no longer in force. This one either shows a
> verifiable citation with its validity, or abstains.

## The headline claim

The project is built to prove one number:

> The chapter-8 pipeline fails X out of 10 validity traps. This system fails 0 out of 10, and anyone
> can reproduce it with one command.

A *validity trap* is a question whose "obvious" answer is an amended or repealed regulation.

## What it is not

It shows what the published regulations say, with citations. **It is not legal advice.** That
disclaimer appears in every answer.

Next: [2. Preparing the corpus](02-preparing-the-corpus.md)
