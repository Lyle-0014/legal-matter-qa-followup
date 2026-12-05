from src.legal_qa_service import MatterIntake, should_follow_up


def main() -> None:
    intake = MatterIntake("matter-104", "When does the response period end?", "signed-engagement.pdf", 7)
    print({"matter_id": intake.matter_id, "document": intake.signed_document, "follow_up_due": should_follow_up(7, intake.follow_up_days)})


if __name__ == "__main__":
    main()

